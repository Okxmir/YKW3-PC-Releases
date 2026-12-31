"""Produces font, pictogram and sign editing without changing the basic packs."""
import argparse, csv, io, json, os, struct, zlib
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
from PIL import Image,ImageDraw
import zstandard as zstd
from check_locations import police,entries,body
from textures import PACK,ORDER,WORK
from deliver import ecrire,digest,PROOF

FILE='Enseignes.yhp'
MAGIC=b'YWHDSG01'
HEADER=struct.Struct('<8sII')
ROW=struct.Struct('<Q8HII')
LIMIT=64*1024**2

def load_pixels(f,row):
    code,w,h,fmt,k,*_=row
    b=body(f,row)
    if zstd.frame_content_size(b)!=w*h*k*k*4 or not zstd.get_frame_parameters(b).has_checksum:
        raise ValueError(f.name)
    stream=zstd.ZstdDecompressor().decompress(b,allow_extra_data=False)
    return np.cumsum(np.frombuffer(stream,np.uint8).reshape((h*k,w*k,4)),axis=0,dtype=np.uint8)

def load_patch(path):
    if not path.exists():return {}
    if path.stat().st_size>16*1024**2:raise ValueError(FILE)
    content=path.read_bytes()
    signature,n,stride=HEADER.unpack_from(content)
    if signature!=MAGIC or not 1<=n<=4096 or stride!=ROW.size:raise ValueError(FILE)
    payload=content[HEADER.size:]
    if not ROW.size*n<=zstd.frame_content_size(payload)<=LIMIT or not zstd.get_frame_parameters(payload).has_checksum:
        raise ValueError(FILE)
    data=zstd.ZstdDecompressor().decompress(payload,max_output_size=LIMIT,allow_extra_data=False)
    pos=0
    table=defaultdict(list)
    for i in range(n):
        *key,x,y,w,h,crc_in,crc_out=ROW.unpack_from(data,pos)
        pos+=stride
        _,tw,th,fmt,k=key
        if not (1<=tw<=1024 and 1<=th<=1024 and fmt<14 and k in (2,4) and w and h and x+w<=th*k and y+h<=tw*k):
            raise ValueError((key,x,y,w,h))
        end=pos+w*h*4
        if end>len(data) or zlib.crc32(data[pos:end])!=crc_out:raise ValueError(key)
        patches=table[tuple(key)]
        if any(x<xx+len(part) and xx<x+w and y<yy+part.shape[1] and yy<y+h for xx,yy,_,part in patches):
            raise ValueError((key,'superposition'))
        patches.append((x,y,crc_in,np.frombuffer(data,np.uint8,w*h*4,pos).reshape((w,h,4))))
        pos=end
    if pos!=len(data):raise ValueError('End of file')
    return dict(table)

def apply_patch(pixels,parts):
    for x,y,crc,section in parts:
        w,h,_=section.shape
        area=pixels[x:x+w,y:y+h]
        if zlib.crc32(area.tobytes())!=crc:raise ValueError((x,y,'base différente'))
        area[:]=section

def make(pack,preview=None):
    from labels import recipes
    from hd_display import finitions
    tasks=recipes(police(pack))
    detail=dict(enseignes_et_lieux=sum(len(h.split()) for h,*_ in tasks))
    tasks.extend(finitions(pack,detail))
    jobs=defaultdict(list)
    for hashes,rect,name,func in tasks:
        for code in hashes.split():jobs[int(code,16)].append((rect,name,func))
    report={'planches':[],'detail':detail}
    data=bytearray()
    count=changed=covered=alpha_pixels=0
    for cat in ORDER:
        with (pack/(cat+'.yhd')).open('rb') as binary:
            for row in entries(binary):
                code,w,h,fmt,k=row[:5]
                if code not in jobs:continue
                original=load_pixels(binary,row).transpose(1,0,2).copy()
                info=dict(empreinte=f'{code:016x}',pack=cat+'.yhd',zones=[])
                visits=np.zeros(original.shape[:2],bool)
                for rect,name,func in jobs.pop(code):
                    x0,y0,x1,y1=[round(n*k) for n in rect]
                    if not (0<=x0<x1<=h*k and 0<=y0<y1<=w*k):raise ValueError((rect,name,original.shape))
                    region=np.s_[y0:y1,x0:x1]
                    if visits[region].any():raise ValueError(('Zones superposées',name))
                    visits[region]=1
                    old=original[region].copy()
                    new=func(old.copy())
                    if old.shape!=new.shape or new.dtype!=np.uint8:raise ValueError(name)
                    changes=int(np.count_nonzero(np.any(old!=new,axis=2)))
                    if changes<12:raise ValueError(('Aucun effet',name))
                    alpha=int(np.count_nonzero(old[:,:,3]!=new[:,:,3]))
                    part=new.transpose(1,0,2).tobytes()
                    before=zlib.crc32(old.transpose(1,0,2).tobytes())
                    data.extend(ROW.pack(*row[:5],x0,y0,x1-x0,y1-y0,before,zlib.crc32(part)))
                    data.extend(part)
                    info['zones'].append(dict(libelle=name,rectangle=[x0,y0,x1,y1],pixels_modifies=changes,alpha_modifie=alpha))
                    if preview:
                        output=preview/('%03d-%016x.png'%(count,code))
                        ww,hh=old.shape[1],old.shape[0]
                        canvas=Image.new('RGBA',(ww*2+10,hh),(217,235,246,255))
                        for dx,im in ((0,old),(ww+10,new)):canvas.alpha_composite(Image.fromarray(im),(dx,0))
                        buf=io.BytesIO()
                        canvas.convert('RGB').save(buf,format='PNG');ecrire(output,buf.getvalue())
                    count+=1
                    changed+=changes
                    covered+=new.shape[0]*new.shape[1]
                    alpha_pixels+=alpha
                report['planches'].append(info)
    if jobs or not 0<count<=4096 or len(data)>LIMIT:raise ValueError((list(jobs),count,len(data)))
    report.update(atlas=len(report['planches']),zones=count,pixels_dans_les_zones=covered,
                  pixels_modifies=changed,alpha_modifie=alpha_pixels)
    buf=HEADER.pack(MAGIC,count,ROW.size)+zstd.ZstdCompressor(level=12,write_checksum=True).compress(data)
    if len(buf)>16*1024**2:raise ValueError(('Retouches trop volumineuses',len(buf)))
    report['detail']['octets_decompresses']=len(data)
    report['detail']['zones_interface']=report['zones']-report['detail']['enseignes_et_lieux']
    return buf,report

def check(pack,archive,report):
    patches=load_patch(archive)
    seen=set()
    changed=covered=zones=checked=alpha=0
    for cat in ORDER:
        with (pack/(cat+'.yhd')).open('rb') as binary:
            for r in entries(binary):
                key=tuple(r[:5])
                if key not in patches:continue
                if key in seen:raise ValueError(key)
                seen.add(key)
                pixels=load_pixels(binary,r)
                copy=pixels.copy()
                mask=np.zeros(pixels.shape[:2],bool)
                apply_patch(copy,patches[key])
                for x,y,crc,section in patches[key]:
                    w,h,_=section.shape
                    mask[x:x+w,y:y+h]=True
                    zones+=1
                diff=np.any(pixels!=copy,axis=2)
                if (diff&~mask).any():raise ValueError(key)
                checked+=mask.size
                changed+=int(diff.sum())
                covered+=int(mask.sum())
                alpha+=int(np.sum(copy[:,:,3]!=pixels[:,:,3]))
    if (patches.keys()!=seen or zones!=report['zones'] or covered!=report['pixels_dans_les_zones']
        or alpha!=report['alpha_modifie'] or changed!=report['pixels_modifies']):raise ValueError('Relecture')
    report.update(fichier=FILE,octets=archive.stat().st_size,sha256=digest(archive),pixels_relus=checked,ecarts_hors_zone=0)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pack',default=PACK,type=Path)
    p.add_argument('--vers',type=Path,help='Dossier d’essai neuf dans work/qualite')
    p.add_argument('--verifier',action='store_true')
    p.add_argument('--sans-apercus',action='store_true',help='Omet les vignettes dans un dossier d’essai')
    a=p.parse_args()
    base=a.pack
    target=base
    if a.vers:
        if not a.vers.resolve().is_relative_to((WORK/'qualite').resolve()) or a.verifier:raise ValueError(a.vers)
        a.vers.mkdir(parents=True,exist_ok=False)
        target=a.vers
        for f in base.iterdir():
            if f.suffix in ('.yhd','.yhv','.yht','.yvc'):(target/f.name).hardlink_to(f)
    data,report=make(base,(target/'apercus') if a.vers and not a.sans_apercus else None)
    if not a.verifier:ecrire(target/FILE,data)
    if (target/FILE).read_bytes()!=data:raise ValueError('Lettering data')
    check(base,target/FILE,report)
    if not a.verifier:
        ecrire((target if a.vers else PROOF)/'enseignes.json',json.dumps(report,indent=2,ensure_ascii=False))
    print({k:v for k,v in report.items() if k!='planches'})
