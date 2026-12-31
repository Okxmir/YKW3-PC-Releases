"""Recreates the GPU keys for Level-5 tiles, then compares each byte before and after Vulkan transfer."""
import argparse, csv, json, os, re, struct, subprocess, time, zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from test_folders import emplacement
import numpy as np
import zstandard as zstd
from codec import WORK,ROOT,BUILD
import textures as tx
from deliver import ecrire,digest
from signs import FILE,load_patch,apply_patch

HEADER=struct.Struct('<QHHHH')

def inventaire():
    entries=tx.candidates()
    with tx.RAW.open('rb') as f:
        for (code,w,h,fmt),r in entries.items():
            f.seek(r['offset'])
            tiles=np.frombuffer(f.read(r['size']),np.uint8).reshape((r['h']//8,r['w']//8,-1)).transpose(1,0,2)
            if (r['w'],r['h'])!=(h,w):
                buf=np.zeros((h//8,w//8,tiles.shape[2]),np.uint8)
                buf[:r['w']//8,:r['h']//8]=tiles
                tiles=buf
            if int(tx.tex_hash(tiles.tobytes()),16)!=code:raise ValueError(('tuiles',r['gpu'],w,h,fmt))
    return entries

def catalogue(folder,entries,integral,patches=()):
    seen=set()
    for path in sorted(folder.glob('*.yhd')):
        with path.open('rb') as f:
            magic,n,size=tx.HEADER.unpack(f.read(tx.HEADER.size))
            if magic!=tx.MAGIC or size!=tx.ENTRY.size or n>len(entries):raise ValueError(path)
            rows=[tx.ENTRY.unpack(f.read(size)) for _ in range(n)]
            position=f.tell()
        for i,(code,w,h,fmt,factor,start,num,flags) in enumerate(rows):
            key=(code,w,h,fmt)
            if key not in entries or key in seen or tx.choose(entries[key])[0]!=factor:raise ValueError(key)
            if position!=start or not 0<num<=96*2**20 or flags!=1: raise ValueError((path,i))
            position+=num
            seen.add(key)
            if integral or key+(factor,) in patches or code in (0x9f2840c242dda948,0xd69531203f08d314) or i in (0,1,n//2,n-1):yield path,key+(factor,),start,num
        if position!=path.stat().st_size:raise ValueError(path)
    if seen!=entries.keys():raise ValueError('Incomplete inventory')

def reference(row,patches=None):
    path,k,offset,num=row
    _,w,h,_,factor=k
    count=w*h*factor**2*4
    with path.open('rb') as f:
        f.seek(offset)
        b=f.read(num)
    if zstd.frame_content_size(b)!=count or not zstd.get_frame_parameters(b).has_checksum: raise ValueError(k)
    buf=zstd.ZstdDecompressor().decompress(b,max_output_size=count,allow_extra_data=False)
    if len(buf)!=count:raise ValueError(k)
    a=np.frombuffer(buf,np.uint8).reshape((h*factor,w*factor,4))
    pixels=np.cumsum(a,axis=0,dtype=np.uint8)
    if patches and k in patches:apply_patch(pixels,patches[k])
    return pixels,zlib.crc32(pixels)

def valider_chargements(logs,patches):
    """Separate the course from the inventory of the two auxiliary compositions. Eyepo's books are taken from the Pad board. Both calls to Services.apply must lead to a single additional reading of the Pad. """
    main,annexes=re.split(r'^remaster: texturesHD=',logs,flags=re.M)
    medal,services=re.split(r'^legendes_gpu=\d+\r?$',annexes,flags=re.M)
    service,fin=re.split(r'^services_gpu=\d+\r?$',services,flags=re.M)
    def releve(s):
        return sorted((code,int(n)) for code,n in re.findall(r'lettrage: image=([0-9a-f]{16}) zones=(\d+)',s))
    attendu=sorted((f'{k[0]:016x}',len(parts)) for k,parts in patches.items())
    etapes=[(main,attendu),(medal,[q for q in attendu if q[0]=='da0db3d8a03f6c4a']),
            (service,[q for q in attendu if q[0]=='45beca816b589dd8']),(fin,[])]
    for i,(bloc,wanted) in enumerate(etapes):
        lu=releve(bloc)
        if lu!=wanted:raise ValueError(('Enseignes',i,wanted,lu))
    return {'inventaire':len(attendu),'medallium':len(etapes[1][1]),'services':len(etapes[2][1])}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('nom')
    parser.add_argument('--integral',action='store_true')
    parser.add_argument('--pack',type=Path,default=tx.PACK)
    parser.add_argument('--taches',type=int,choices=range(1,9),default=4)
    args=parser.parse_args()
    base=emplacement(args.nom,True)
    env={**os.environ,'YKW3_TEST_DATA':str(base),'YKW3_TEST_PACK':str(args.pack.resolve())}
    base.mkdir(parents=True)
    t0=time.monotonic()
    entries=inventaire()
    signs=args.pack/FILE
    patches=load_patch(signs)
    rows=list(catalogue(args.pack,entries,args.integral,patches))
    if patches.keys()-{r[1] for r in rows}:raise ValueError('Not present or incompatible expansion')
    if not rows: raise ValueError('Archives absent')
    print(len(entries),'clés recréées,',len(rows),'à contrôler',flush=True)
    with (base/'requete.bin').open('wb') as f:
        for _,k,_,_ in rows:f.write(HEADER.pack(*k))
    crcs=[]
    total=0
    with (base/'controle.log').open('wb') as log:
        proc=subprocess.Popen([BUILD/'controletex.exe'],cwd=BUILD,stdin=subprocess.PIPE,stdout=log,stderr=log,
                              env=env,bufsize=2**20,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with proc.stdin,ThreadPoolExecutor(args.taches) as pool:
                # Cap the number of decoded surfaces in flight even on older Python versions.
                depth=2*args.taches
                work={i:pool.submit(reference,row,patches) for i,row in enumerate(rows[:depth])}
                for i,(path,k,_,_) in enumerate(rows):
                    pixels,crc=work.pop(i).result()
                    if i+depth<len(rows):work[i+depth]=pool.submit(reference,rows[i+depth],patches)
                    crcs.append((*k,crc))
                    size=pixels.nbytes
                    if proc.stdin.write(memoryview(pixels).cast('B'))!=size:raise IOError('Incomplete Writing')
                    total+=size
                    if (i+1)%1000==0:print(path.name,i+1,round(total/2**30,2),'Gio',flush=True)
        finally:
            result=proc.wait(timeout=90)
    logs=(base/'controle.log').read_text('utf8',errors='replace')
    if result:raise RuntimeError(logs[-700:])
    chargements=valider_chargements(logs,patches)
    detail=dict(chargements=chargements,atlas=len(patches),zones=sum(map(len,patches.values())),sha256=digest(signs) if signs.exists() else None)
    # GPU matrix transposed. Test the two rectangles actually visible,
    # including the left shift of two points from the icon to rest.
    bord=[]
    for row in rows:
        k=row[1]
        if k[0]!=0x04c17a6efd110441 or k not in patches:continue
        image,_=reference(row,patches)
        for x,y,w,h in ((82,32,46,37),(132,35,44,34)):
            s=k[-1]
            alpha=image[x*s:(x+w)*s,y*s:(y+h)*s,3]
            limit=int(max(alpha[0].max(),alpha[:,0].max(),alpha[-1].max(),alpha[:,-1].max()))
            if limit>24 or np.mean(alpha>240)<.42:raise ValueError(('Découpe défilement',x,y,limit))
            bord.append(limit)
    detail['alpha_max_bord_defilement']=bord
    with (base/'verification.tsv').open() as f:
        for a,b in zip(crcs,csv.DictReader(f,delimiter='\t'),strict=True):
            if a!=(int(b['hash'],16),int(b['w']),int(b['h']),int(b['fmt']),int(b['facteur']),int(b['crc32'])):
                raise ValueError((a,b))
    from PIL import Image
    art=np.fromfile(base/'legendes.bin',dtype=np.uint8).reshape((248,208,4)).transpose(1,0,2)
    Image.fromarray(art).save(base/'legendes.png')
    if not np.any(art[:104,:140,3]) or not np.any(art[104:,:140,3]):raise ValueError('Text absent')
    if not np.any(art[:104,-72:,3]) or not np.any(art[104:,-72:,3]):raise ValueError('Pictogram absent')
    if np.any(art[:104,159:161,3]) or np.any(art[104:,146:149,3]):raise ValueError('Legend not separated')
    if np.any(art[:,240:,3]):raise ValueError('Remains of the old icon on the last two columns')
    combined=int(re.search(r'legendes_gpu=(\d+)',logs)[1])
    row=next(row for row in rows if row[1][0]==0x9f2840c242dda948)
    copy,_=reference(row,patches)
    copy[832:1080,480:688]=art.transpose(1,0,2)
    if zlib.crc32(copy)!=combined:raise ValueError('Legend after transfer')
    cell=np.fromfile(base/'services.bin',dtype=np.uint8).reshape((960,120,4)).transpose(1,0,2)
    Image.fromarray(cell).save(base/'services.png')
    if not all(np.any(cell[:,i:j,3]>240) for i,j in [(82,186),(197,438),(505,609),(625,934)]):
        raise ValueError('Icon or missing text')
    if any(np.any(cell[:,i:j,3]) for i,j in [(0,82),(186,197),(438,505),(609,625),(934,960)]):
        raise ValueError('Text and book not separated')
    if np.any(cell[:7,:,3]) or np.any(cell[-7:,:,3]):raise ValueError('Overflow of services')
    checked=int(re.search(r'services_gpu=(\d+)',logs)[1])
    row=next(row for row in rows if row[1][0]==0xd69531203f08d314)
    copy,_=reference(row,patches)
    copy[:960,876:996]=cell.transpose(1,0,2)
    if zlib.crc32(copy)!=checked:raise ValueError('Post-transfer services')
    n=len(rows)
    if f'texturesHD={n} ' not in logs or 'erreurs=0' not in logs:raise ValueError(logs[-700:])
    driver,gpu=re.search(r'pilote=(\S+) adaptateur=([^\r\n]+)',logs).groups()
    reads,workers=map(int,re.search(r'lectures_paralleles=(\d+) threads=(\d+)',logs).groups())
    data={'integral':args.integral,'pilote':driver,'carte':gpu,'cles_recalculees':len(entries),'enseignes':detail,
          'empreintes_distinctes':len({k[0] for k in entries}),'textures':n,'octets_rgba':total,
          'lectures_paralleles':reads,'lecteurs':workers,'rejets_conformes':3*n,
          'geometries':len({(w*s,h*s) for _,w,h,fmt,s,crc in crcs}),'formats':dict(Counter(fmt for _,w,h,fmt,s,c in crcs)),
          'archives':dict(Counter(p.name for p,*_ in rows)),'crc32_identiques':n,
          'ecarts_decodage_octet_par_octet':0,'ecarts_retour_vulkan_octet_par_octet':0,
          'legendes_medallium':{'touches':2,'hors_zone':0,'crc32_apres_composition_et_transfert':combined},
          'legendes_relais':{'touches':2,'hors_zone':0,'crc32_apres_composition_et_transfert':checked},
          'secondes':round(time.monotonic()-t0,2)}
    s=json.dumps(data,ensure_ascii=False,indent=2)
    ecrire(base/'bilan.json',s)
    if args.integral:ecrire(ROOT/'rapports/lecteur-textures.json',s)
    print(s)

if __name__=='__main__':main()
