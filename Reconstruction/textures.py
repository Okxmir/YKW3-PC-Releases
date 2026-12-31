"""Produces RGBA8 Zstd streams by category. Verifies geometry, meaning and alpha. Relaunches possible by category, without touching either the ROM or archives already finalized."""
from pathlib import Path
from test_folders import emplacement
import argparse, csv, json, os, struct, time, collections, threading, shutil, hashlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
import zstandard as zstd
from extract import WORK,RAW,ANALYSIS,open_image,load_index
from codec import ROOT,tex_hash

PACK=ROOT/'YoKaiWatch3'/'HD'
HEADER=struct.Struct('<8sII')
ENTRY=struct.Struct('<QHHHHQII')
MAGIC=b'YWHDTX02'
LOCAL=threading.local()
ORDER='libelles interface personnages portraits yokai medailles objets illustrations evenements accessoires effets polices autres decors'.split()
def choose(r):
    w,h,fmt,cat=r['w'],r['h'],r['fmt'],r['cat']
    scale=4 if max(w,h)<=512 and (cat!='decors' or w*h<=65536) else 2
    if cat=='polices': return (4,0.,'polices')
    if fmt in (5,6,7,8,9,10,11):return (scale,0.,'canaux')
    if cat=='effets':return (scale,.36 if fmt in (0,4,12,13) else .0,'effets')
    if cat=='libelles':return (scale,.58,'libelles')
    if cat in ('interface','objets'):return (scale,.72,'interface')
    if cat=='decors':return (scale,.83,'decors')
    return (scale,.87,'art')

def candidates():
    result={}
    with (ANALYSIS/'candidats.tsv').open(encoding='ascii') as f:
        for i,(r,line) in enumerate(zip(load_index(),f,strict=True)):
            j,t,y,*rest=line.rstrip().split('\t')
            if int(j)!=i or y!=r['hash']: raise ValueError(f'Index désynchronisé {i}')
            # The vertical-first 8x8 Morton arrangement of Level-5 tiling becomes transposed on the GPU.
            w,h=r['w'],r['h']
            W,H=1<<(w-1).bit_length(),1<<(h-1).bit_length()
            if (w,h)!=(W,H):
                # Rotated, padded to the PICA surface. Both glyph atlases verified byte for byte with F10.
                with RAW.open('rb') as binary:
                    binary.seek(r['offset'])
                    tiles=np.frombuffer(binary.read(r['size']),np.uint8).reshape((h//8,w//8,-1)).transpose(1,0,2)
                    padded=np.zeros((W//8,H//8,tiles.shape[2]),np.uint8)
                    padded[:w//8,:h//8]=tiles
                    t=tex_hash(padded.tobytes())
            key=(int(t,16),H,W,r['fmt'])
            if key in result: raise ValueError(f'Identifiant ambigu {i} {key}')
            r['gpu']=t
            result[key]=r
    return result

def compress(key,factor,pixels):
    if not hasattr(LOCAL,'enc'):
        LOCAL.enc=zstd.ZstdCompressor(level=3,write_checksum=True)
    pixels=np.ascontiguousarray(pixels.transpose(1,0,2))
    h,w,_=pixels.shape
    if w>key[1]*factor or h>key[2]*factor: raise ValueError('Sens ou dimensions incorrectes')
    if w!=key[1]*factor or h!=key[2]*factor:
        pad=np.zeros((key[2]*factor,key[1]*factor,4),np.uint8)
        pad[:h,:w]=pixels
        pixels=pad
    delta=np.empty_like(pixels)
    delta[0]=pixels[0]
    np.subtract(pixels[1:],pixels[:-1],out=delta[1:])
    return LOCAL.enc.compress(memoryview(delta).cast('B')),1

def enhance(category,items,net,dest,workers,clock):
    final=dest/(category+'.yhd')
    if final.exists():
        with final.open('rb') as f: magic,n,size=HEADER.unpack(f.read(HEADER.size))
        if (magic,n,size)!=(MAGIC,len(items),ENTRY.size):raise ValueError(f'Archive existante différente {final}')
        print(category,n,'déjà présent',flush=True)
        return
    groups=collections.defaultdict(list)
    for k,r in items.items():
        factor,strength,kind=choose(r)
        groups[r['w'],r['h'],factor,strength,kind].append((k,r))
    from fidelity import choix
    rules=choix()
    profiles={}
    local_names=None
    if category in ('interface','pilote') and any('/mmname/en/' in r['name'] or '/mm_wmap' in r['name'] for r in items.values()):
        from locations import Lieux,font_image
        local_names=Lieux(font_image(net))
    if category in ('portraits','pilote'):
        import expressions
        profiles=expressions.index()
    pending=collections.deque()
    entries=[]
    stats=collections.Counter()
    partial=final.with_name(final.name+f'.{os.getpid()}.part')
    t0=time.monotonic()
    if shutil.disk_usage(dest).free < 25*2**30:
        raise OSError('Less than 25 Gio of margin on volume')
    with RAW.open('rb') as binary,partial.open('xb') as f,ThreadPoolExecutor(max_workers=workers) as pool:
        def drain():
            k,factor,future=pending.popleft()
            body,flags=future.result()
            entries.append(ENTRY.pack(*k,factor,f.tell(),len(body),flags))
            f.write(body)
            if len(entries)%500==0:
                print(category,len(entries),'/',len(items),round(f.tell()/2**20,1),'Mio',round(time.monotonic()-clock,1),'s',flush=True)
                if shutil.disk_usage(dest).free < 24*2**30: raise OSError('Margin of reached volume')
        f.write(HEADER.pack(MAGIC,len(items),ENTRY.size))
        f.write(bytes(len(items)*ENTRY.size))
        for (w,h,factor,strength,kind),rows in sorted(groups.items(),key=lambda g:-g[0][0]*g[0][1]):
            batch=max(1,min(48,380000//((w+36)*(h+36))))
            for i in range(0,len(rows),batch):
                part=rows[i:i+batch]
                imgs=[open_image(binary,r) for _,r in part]
                alpha=any(im.getextrema()[3][0]!=255 for im in imgs)
                protections=[rules.get((r['gpu'],r['w'],r['h']),0) for _,r in part]
                stats['details']+=sum(bool(v) for v in protections)
                out=net.textures(imgs,factor,strength,kind,alpha,protections)
                if out.shape!=(len(part),h*factor,w*factor,4):raise ValueError('Dimensions de sortie')
                if not alpha and out[...,3].min()!=255:raise ValueError('Transparency added')
                for j,(k,r) in enumerate(part):
                    if local_names and r['gpu'] in local_names.data:
                        plates,signs=local_names.apply(r,out[j])
                        stats['plans_annotes']+=1
                        stats['noms_de_lieux']+=plates
                        stats['panneaux_directionnels']+=signs
                    if r['name'] in profiles:
                        expressions.process(profiles[r['name']],imgs[j],out[j],factor,net,strength,protections[j],stats)
                    stats['x'+str(factor)]+=1
                    stats['ia' if strength else 'interpolation']+=1
                    stats['pixels']+=w*h*factor*factor
                    pending.append((k,factor,pool.submit(compress,k,factor,out[j])))
                    if len(pending)>max(4,2*workers):drain()
        while pending:drain()
        if len(entries)!=len(items):raise ValueError('Incomplete index')
        if category=='interface' and (stats['plans_annotes'],stats['noms_de_lieux'],stats['panneaux_directionnels'])!=(46,243,37):
            raise ValueError('Incomplete site survey')
        stats['octets']=f.tell()
        f.seek(HEADER.size)
        f.write(b''.join(entries))
        f.flush()
        os.fsync(f.fileno())
    partial.rename(final)
    stats['secondes']=round(time.monotonic()-t0,2)
    print(category,'terminé',dict(stats),flush=True)
    d=ANALYSIS/'traitements'/dest.name
    d.mkdir(exist_ok=True,parents=True)
    (d/(category+'.json')).write_text(json.dumps(stats,indent=2))

def run(args):
    from ai import Anime
    d=Path(args.sortie).resolve()
    d.mkdir(exist_ok=True,parents=True)
    started=time.monotonic()
    archive=candidates()
    net=Anime()
    if args.essai:
        known={line.split()[2] for line in (emplacement(args.essai)/'profil/textures.log').read_text().splitlines() if len(line.split())==7}
        subset={k:r for k,r in archive.items() if r['gpu'] in known}
        if not subset: raise ValueError('No texture recognized')
        enhance('pilote',subset,net,d,args.cpu,started)
    else:
        cats=args.categories or ORDER
        if not args.categories and set(cats)!=set(r['cat'] for r in archive.values()):raise ValueError('Unforeseen categories')
        for category in cats:
            subset={k:r for k,r in archive.items() if r['cat']==category}
            if not subset: raise ValueError(category)
            enhance(category,subset,net,d,args.cpu,started)
    print('Temps',round(time.monotonic()-started,1),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--categories',nargs='+',choices=ORDER)
    p.add_argument('--essai')
    p.add_argument('--sortie',default=PACK)
    p.add_argument('--cpu',type=int,default=4,choices=range(1,13))
    run(p.parse_args())
