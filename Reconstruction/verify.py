"""Independent verification of dimensions, correspondence prints and archives."""
import argparse,io,os,zlib,json,time,collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import zstandard as zstd
import textures as tx
import cutscenes as mv
import timeline as ch

def check(ok,msg):
    if not ok: raise ValueError(msg)
def verify_category(params):
    file,archive,integral=params
    records=[]
    stats=collections.Counter()
    seen=set()
    z=zstd.ZstdDecompressor()
    with file.open('rb') as f,tx.RAW.open('rb') as src:
        magic,n,size=tx.HEADER.unpack(f.read(tx.HEADER.size))
        check((magic,n,size)==(tx.MAGIC,len(archive),tx.ENTRY.size),file)
        rows=[tx.ENTRY.unpack(f.read(size)) for _ in range(n)]
        for i,(code,w,h,fmt,factor,offset,num,flags) in enumerate(rows):
            k=(code,w,h,fmt)
            check(k in archive and k not in seen and offset==f.tell() and flags==1 and num<96*2**20,k)
            seen.add(k)
            r=archive[k]
            check(factor==tx.choose(r)[0],k)
            buf=f.read(num)
            expected=4*w*h*factor*factor
            check(zstd.frame_content_size(buf)==expected,k)
            check(zstd.get_frame_parameters(buf).has_checksum,k)
            raw=z.decompress(buf,max_output_size=expected,allow_extra_data=False)
            check(len(raw)==expected,k)
            stats['x'+str(factor)]+=1
            stats['decoded']+=expected
            stats['zstd']+=1
            if integral or i%83==0 or i in (0,n-1) or w!=r['h'] or h!=r['w']:
                arr=np.frombuffer(raw,'u1').reshape(h*factor,w*factor,4)
                arr=np.cumsum(arr,axis=0,dtype=np.uint8).transpose(1,0,2)[:r['h']*factor,:r['w']*factor]
                # Roughly project back to source for a diagnostic only. This is not a claim of artistic quality.
                img=np.asarray(tx.open_image(src,r))
                ary=np.asarray(Image.fromarray(arr).resize((r['w'],r['h']),Image.Resampling.BOX))
                diff=np.abs(ary.astype(np.int16)-img)
                if integral:
                    from sharpness import mesures
                    records.append(mesures(img,ary,r,factor))
                stats['alpha_n']+=1
                stats['alpha_mae_sum']+=float(np.mean(diff[...,3]))
                if np.all(img[...,3]==255):check(np.all(arr[...,3]==255),k)
                if np.all(img[...,3]==0):check(np.all(arr[...,3]==0),k)
                if np.any(img[...,3]>128):
                    stats['rgb_n']+=1
                    stats['rgb_mae_sum']+=float(np.mean(diff[img[...,3]>128,:3]))
        check(not f.read(1) and len(seen)==len(archive),file)
    stats['bytes']=file.stat().st_size
    print(file.name,stats['zstd'],'OK',flush=True)
    return file.name,dict(stats),records

def verify_movie(params):
    file,info,all_frames=params
    stats=collections.Counter()
    lines=(tx.ANALYSIS/(file.stem+'.frames')).read_text().splitlines()
    h=info['height'];parts=h//240
    check(len(lines)==info['frames'],file)
    expected={}
    with file.with_suffix('.yht').open('rb') as timing:
        check(ch.HEADER.unpack(timing.read(ch.HEADER.size))==(ch.MAGIC,len(lines),parts),file)
        for i,line in enumerate(lines):
            fields=[int(x,16) for x in line.split()]
            for p in range(parts):
                j=(0 if h==240 else 3)+3*p
                k=tuple(fields[j:j+3])
                expected.setdefault(k,(i,p))
                check(ch.ROW.unpack(timing.read(ch.ROW.size))[:3]==k,(file,i))
        check(not timing.read(1),file)
    with file.open('rb') as f:
        magic,n,size=mv.HEADER.unpack(f.read(mv.HEADER.size))
        check((magic,n,size)==(mv.MAGIC,len(expected),mv.ENTRY.size),file)
        rows=[mv.ENTRY.unpack(f.read(size)) for _ in range(n)]
        for i,(a,b,c,off,num,idx,part,crc) in enumerate(rows):
            check(f.tell()==off and expected.pop((a,b,c))==(idx,part),(file,i))
            buf=f.read(num)
            check(num==len(buf) and zlib.crc32(buf)==crc and buf[-2:]==b'\xff\xd9',(file,i))
            with Image.open(io.BytesIO(buf)) as pic:
                check(pic.size==(1600,960) and pic.mode=='RGB',(file,i))
                if all_frames or i%60==0 or i==len(rows)-1:
                    pic.load();stats['jpeg_decoded']+=1
            stats['jpeg_checked']+=1
        check(not expected and not f.read(1),file)
    stats.update(frames=len(lines),segments=len(lines)*parts,bytes=file.stat().st_size)
    print(file.name,stats['jpeg_checked'],'OK',flush=True)
    return file.name,dict(stats)

def run(args):
    t0=time.monotonic()
    d=Path(args.pack)
    out=Path(args.rapport)
    out.mkdir(exist_ok=True,parents=True)
    with ThreadPoolExecutor(max_workers=args.cpu) as pool:
        if not args.films:
            entries=tx.candidates()
            groups={cat:{k:r for k,r in entries.items() if r['cat']==cat} for cat in tx.ORDER}
            tests=[(d/(cat+'.yhd'),items,args.integral) for cat,items in groups.items()]
            cats=list(pool.map(verify_category,tests))
            res={k:v for k,v,_ in cats}
            if args.integral:
                from sharpness import enregistrer
                rows=[r for k,v,data in cats for r in data]
                check(len(rows)==len(entries),'Nombre de comparaisons')
                enregistrer(out/'comparaisons.tsv',rows)
            summary=sum((collections.Counter(v) for v in res.values()),collections.Counter())
            check(len(entries)==summary['zstd'],'Nombre de textures')
            for k in ('alpha','rgb'):
                summary[k+'_mae']=round(summary[k+'_mae_sum']/summary[k+'_n'],5)
            (out/'controle-images.json').write_text(json.dumps(dict(total=summary,archives=res),indent=2))
            print(dict(summary),flush=True)
        if not args.images:
            data=json.loads((tx.ANALYSIS/'mobiclip.json').read_text())
            res=dict(pool.map(verify_movie,[(d/(name+'.yhv'),info,args.integral) for name,info in data.items()]))
            summary=sum((collections.Counter(v) for v in res.values()),collections.Counter())
            (out/'controle-films.json').write_text(json.dumps(dict(total=summary,archives=res),indent=2))
            print(dict(summary),flush=True)
    print('Temps',round(time.monotonic()-t0,1))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--pack',default=tx.PACK)
    p.add_argument('--rapport',default=tx.ROOT/'rapports')
    p.add_argument('--cpu',type=int,default=3,choices=range(1,9))
    group=p.add_mutually_exclusive_group()
    group.add_argument('--images',action='store_true')
    group.add_argument('--films',action='store_true')
    p.add_argument('--integral',action='store_true')
    run(p.parse_args())
