"""Checks the name cells and signs of local and general maps. A new workshop can also apply the same pass to already produced packs."""
import argparse,json,os
from pathlib import Path
import numpy as np
from PIL import Image
import zstandard as zstd
from locations import Lieux
from textures import PACK,RAW,ORDER,HEADER,ENTRY,MAGIC,compress,candidates
from deliver import digest,ecrire,WORK,PROOF

def entries(f):
    magic,n,stride=HEADER.unpack(f.read(HEADER.size))
    if magic!=MAGIC or stride!=ENTRY.size or not 1<=n<=28334:raise ValueError(f.name)
    rows=[ENTRY.unpack(f.read(stride)) for _ in range(n)]
    pos=f.tell()
    for code,w,h,fmt,factor,a,b,c in rows:
        if c!=1 or pos!=a or factor not in (2,4) or b>96*2**20:raise ValueError(hex(code))
        pos+=b
    if pos!=os.fstat(f.fileno()).st_size:raise ValueError(f.name)
    return rows

def body(f,r):
    f.seek(r[5])
    return f.read(r[6])

def read(f,r):
    code,w,h,fmt,k,*_=r
    if k!=4 or w>1024 or h>1024:raise ValueError(hex(code))
    b=body(f,r)
    if zstd.frame_content_size(b)!=w*h*k*k*4 or not zstd.get_frame_parameters(b).has_checksum:
        raise ValueError(f.name)
    arr=np.frombuffer(zstd.ZstdDecompressor().decompress(b,allow_extra_data=False),np.uint8)
    return np.cumsum(arr.reshape(h*k,w*k,4),axis=0,dtype=np.uint8).transpose(1,0,2).copy()

def police(pack):
    with (pack/'polices.yhd').open('rb') as f:
        row=next(r for r in entries(f) if r[0]==0xea9784a49cce8039)
        return Lieux(Image.fromarray(read(f,row)))

def appliquer(base,folder):
    if not folder.resolve().is_relative_to((WORK/'qualite').resolve()):raise ValueError(folder)
    folder.mkdir(parents=True,exist_ok=False)
    table=police(base)
    sheet=candidates()
    for cat in ORDER:
        name=cat+'.yhd'
        if cat!='interface':(folder/name).hardlink_to(base/name)
    with (base/'interface.yhd').open('rb') as src,(folder/'interface.part').open('xb') as dst:
        rows=entries(src)
        dst.write(HEADER.pack(MAGIC,len(rows),ENTRY.size))
        dst.write(bytes(ENTRY.size*len(rows)))
        index=[]
        for r in rows:
            if f'{r[0]:016x}' in table.data:
                pixels=read(src,r)
                table.apply(sheet[r[:4]],pixels)
                b,flags=compress(r[:4],4,pixels)
            else:
                b,flags=body(src,r),r[7]
            index.append(ENTRY.pack(*r[:5],dst.tell(),len(b),flags))
            dst.write(b)
        dst.seek(HEADER.size)
        dst.write(b''.join(index))
        dst.flush()
        os.fsync(dst.fileno())
    (folder/'interface.part').rename(folder/'interface.yhd')

def controler(pack,reference=None):
    font=police(pack)
    table=candidates()
    total=names=signs=world=identical=modified=checked=0
    coverage=set()
    with (pack/'interface.yhd').open('rb') as f,(reference or pack/'interface.yhd').open('rb') as initial:
        rows,before=entries(f),entries(initial)
        for row,ref in zip(rows,before,strict=True):
            if row[:5]!=ref[:5]:raise ValueError('Different index')
            code=f'{row[0]:016x}'
            if code not in font.data:
                if reference:
                    if body(f,row)!=body(initial,ref):raise ValueError('Planche non visée '+code)
                    identical+=1
                continue
            if code in coverage:raise ValueError('Doublon '+code)
            coverage.add(code)
            info=table[row[:4]]
            im=read(f,row)
            previous=read(initial,ref)
            predicted=previous.copy()
            np1,np2=font.apply(info,predicted)
            _,places,roads=font.data[code]
            inside=np.zeros(im.shape[:2],dtype=bool)
            for label,x,y,w,h in places+roads:
                area=np.s_[y*4:(y+h)*4,x*4:(x+w)*4]
                if reference and np.array_equal(im[area],previous[area]):raise ValueError('Cellule inchangée '+label)
                if inside[area].any():raise ValueError('Overlay cells')
                inside[area]=True
            if reference and (not np.array_equal(im[~inside],previous[~inside]) or
                              not np.array_equal(im[:,:,3],previous[:,:,3])):raise ValueError('Hors zone ou alpha '+code)
            # Two independent reconstructions bracket every possible background.
            # Inside an opaque plate (including the glyphs) they must agree
            # exactly. At the rounded edge the original colour contributes
            # once, so a second overprint on that edge is not a valid reference.
            if reference and not np.array_equal(im,predicted):raise ValueError('Transfert incorrect '+code)
            if not reference:
                for entry in places+roads:
                    label,x,y,w,h=entry
                    actual=im[y*4:(y+h)*4,x*4:(x+w)*4]
                    if entry in roads:
                        if not np.array_equal(actual,predicted[y*4:(y+h)*4,x*4:(x+w)*4]):
                            raise ValueError('Relecture panneau '+label)
                        continue
                    lo,hi=actual.copy(),actual.copy()
                    lo[:,:,:3]=0
                    hi[:,:,:3]=255
                    font.plaque(lo,label)
                    font.plaque(hi,label)
                    if np.any(actual<lo) or np.any(actual>hi):
                        raise ValueError('Relecture plaque '+label)
            checked+=im.shape[0]*im.shape[1]
            modified+=int(np.sum((im[:,:,:3]!=previous[:,:,:3]).any(2)))
            total+=1
            if '/mm_wmap' in info['name']:world+=np1
            else:names+=np1
            signs+=np2
    if coverage!=font.data.keys() or (total,names,world,signs)!=(46,196,47,37):raise ValueError('Missing boards')
    values=dict(sha256=digest(pack/'interface.yhd'),planches=total,libelles_quartiers=names,
                libelles_villes=world,panneaux=signs,chaines_distinctes=len(font.lines),
                source_glyphes='fnt/ft_sml.xf',cellules_verifiees=names+world+signs)
    if reference:
        values.update(sha256_reference=digest(reference),pixels_relus=checked,autres_planches_identiques=identical,
                      pixels_retouches=modified,ecarts_hors_zone=0,ecarts_alpha=0)
    return values

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pack',default=PACK,type=Path)
    p.add_argument('--vers',type=Path,help='Répertoire neuf dans work/qualite, sur le même volume')
    p.add_argument('--reference',type=Path,help='Ancien fichier interface.yhd')
    p.add_argument('--rapport',type=Path)
    args=p.parse_args()
    base=args.pack
    if args.vers:
        if args.reference:raise ValueError('Choisir un seul mode')
        appliquer(base,args.vers)
        args.reference=base/'interface.yhd'
        base=args.vers
    report=controler(base,args.reference)
    res=json.dumps(report,indent=2,ensure_ascii=False)
    if args.rapport:
        if not args.rapport.resolve().is_relative_to(PROOF.resolve()):raise ValueError(args.rapport)
        ecrire(args.rapport,res)
    print(res)
