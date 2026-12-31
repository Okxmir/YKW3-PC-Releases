"""Recompose tiles in GPU order and index unique images by print and geometry."""
import collections, csv, json, mmap, os, struct, time
from pathlib import Path
import numpy as np
from codec import EXTRACT, ANALYSIS, WORK, decode, expand, tex_hash

FORMATS = {0:0,1:4,2:2,3:1,4:3,10:5,11:9,12:7,13:10,14:8,15:11,27:12,28:13}
NAMES = ['RGBA8','RGB8','RGB5A1','RGB565','RGBA4','IA8','RG8','I8','A8','IA4','I4','A4','ETC1','ETC1A4']
RAW = WORK/'tiles.bin'
INDEX = ANALYSIS/'textures.tsv'

def untile(f,r):
    fmt=FORMATS[int(r['fmt'])]
    tile_bytes = int(r['bits'])*8
    start=int(r['at'])+int(r['tile_at'])
    pos=start+int(r['tile_pad'])
    table=expand(f[start:start+int(r['tile_len'])])
    pixels=expand(f[pos:pos+int(r['image_len'])])
    if len(pixels)%tile_bytes: raise ValueError(f'Longueur {len(pixels)} non multiple de {tile_bytes}')
    d=np.frombuffer(pixels,dtype=np.uint8).reshape((-1,tile_bytes))
    w,h=int(r['w']),int(r['h'])
    for level in range(int(r['levels'])):
        tw,th=(w+7)//8,(h+7)//8
        count=tw*th
        if not count or len(table)<2*count: break
        ids=np.frombuffer(table,dtype='<u2',count=count)
        table=table[count*2:]
        blank=ids==0xffff
        if blank.any():
            raw=np.zeros((count,tile_bytes),dtype=np.uint8)
            raw[~blank]=d[ids[~blank]]
        else: raw=d[ids]
        yield level,tw*8,th*8,fmt,raw.tobytes()
        w,h=w//2,h//2
    if table and any(table): raise ValueError(f'Tuiles restantes {len(table)}')

def key_name(key):
    code,w,h,fmt=key
    return f'{code}_{w}x{h}_f{fmt}'

def load_index():
    with INDEX.open(encoding='utf8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            for k in ('w','h','fmt','offset','size','copies','level'):
                r[k]=int(r[k])
            yield r

def open_image(f,r):
    f.seek(r['offset'])
    raw=f.read(r['size'])
    if tex_hash(raw)!=r['hash']: raise IOError(f"Empreinte invalide {r['name']}")
    # IMGC describes rows of tiles, with vertical-first Morton order within each tile.
    # The GPU decoder uses horizontal-first Morton order and bottom-up rows.
    from PIL import Image
    w,h=r['w'],r['h']
    rgba=np.asarray(decode(raw,w,h,r['fmt']))[::-1].reshape(h//8,8,w//8,8,4)
    return Image.fromarray(rgba.transpose(0,3,2,1,4).reshape(h,w,4))

def main():
    if RAW.exists() or INDEX.exists():
        raise SystemExit('Index déjà présent. Utiliser un dossier de reconstruction neuf.')
    unique={}; byhash={}; errors=[]; total=0; base=0; t0=time.monotonic()
    files={}
    with (ANALYSIS/'images.tsv').open(encoding='utf8') as inp, RAW.with_suffix('.part').open('xb') as binary, (ANALYSIS/'links.tsv').open('w',encoding='utf8') as refs:
        refs.write('archive\tname\tlevel\tkey\n')
        for fa in EXTRACT.glob('*.fa'):
            with fa.open('rb') as f:
                files[fa.name]=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        for i,r in enumerate(csv.DictReader(inp,delimiter='\t')):
            if i%5000==0:
                print(i,len(unique),binary.tell(),round(time.monotonic()-t0,1),flush=True)
            try:
                for level,w,h,fmt,data in untile(files[r['archive']],r):
                    total+=1
                    if not level: base+=1
                    code=tex_hash(data)
                    key=code,w,h,fmt
                    ref=key_name(key)
                    refs.write(f"{r['archive']}\t{r['name']}\t{level}\t{ref}\n")
                    byhash.setdefault(code,set()).add((w,h,fmt))
                    if key not in unique:
                        unique[key]=dict(hash=code,w=w,h=h,fmt=fmt,format=NAMES[fmt],cat=r['cat'],offset=binary.tell(),size=len(data),copies=1,level=level,archive=r['archive'],name=r['name'])
                        binary.write(data)
                    else:
                        old=unique[key]; old['copies']+=1
                        if old['level']>level or r['cat']=='polices':
                            old.update(level=level,cat=r['cat'],name=r['name'],archive=r['archive'])
            except (ValueError, KeyError, IndexError, struct.error) as error:
                errors.append([r['archive'],r['name'],str(error)])
    for f in files.values(): f.close()
    RAW.with_suffix('.part').rename(RAW)
    with INDEX.open('x',encoding='utf8',newline='') as index:
        writer=csv.DictWriter(index,fieldnames=next(iter(unique.values())).keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader(); writer.writerows(unique.values())
    stats=dict(base=base,with_levels=total,distinct=len(unique),base_distinct=sum(r['level']==0 for r in unique.values()),duplicates=total-len(unique),distinct_hashes=len(byhash),geometry_conflicts=sum(len(s)>1 for s in byhash.values()),formats=dict(collections.Counter(r['format'] for r in unique.values())),categories=dict(collections.Counter(r['cat'] for r in unique.values())),texels=sum(w*h for _,w,h,_ in unique),bytes=RAW.stat().st_size,seconds=round(time.monotonic()-t0,2),errors=len(errors))
    (ANALYSIS/'extraction.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    (ANALYSIS/'unpack-errors.json').write_text(json.dumps(errors,indent=2),encoding='utf8')
    print(stats,errors[:5],flush=True)

if __name__=='__main__': main()
