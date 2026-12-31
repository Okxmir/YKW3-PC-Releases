"""PC panel resources from the cartridge and private pack already built."""
import csv, json, subprocess, tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from codec import EXTRACT,WORK,BUILD,ANALYSIS,decode,tex_hash
import numpy as np
import textures as tx
import zstandard as zstd

def pack(prefixes):
    records={int(row['gpu'],16):row for row in tx.candidates().values() if row['hash'].startswith(prefixes)}
    out={}
    with (tx.PACK/'interface.yhd').open('rb') as f:
        magic,n,size=tx.HEADER.unpack(f.read(tx.HEADER.size))
        if (magic,size)!=(tx.MAGIC,tx.ENTRY.size):raise ValueError('Package format')
        rows=[tx.ENTRY.unpack(f.read(size)) for _ in range(n)]
        for code,w,h,fmt,factor,start,count,flags in rows:
            if code not in records:continue
            r=records[code]
            if (r['w'],r['h'],r['fmt'])!=(h,w,fmt):continue
            f.seek(start)
            delta=zstd.ZstdDecompressor().decompress(f.read(count),max_output_size=w*h*factor*factor*4)
            buf=np.frombuffer(delta,'u1').reshape((h*factor,w*factor,4))
            img=Image.fromarray(np.cumsum(buf,axis=0,dtype=np.uint8).transpose(1,0,2))
            out[r['hash'][:8]]=(img,factor)
    return out

def build():
    dest=BUILD/'illustrations'
    dest.mkdir(parents=True,exist_ok=True)
    records=pack(('2c36eb58','946a358c','908bb9a9'))
    title,k=records['2c36eb58']
    title.crop((0,0,370*k,202*k)).save(dest/'titre.png')
    title.crop((k,225*k,432*k,464*k)).convert('RGB').save(dest/'ville.jpg',quality=97,subsampling=0)
    for code,suffix in [('946a358c','equipe'),('908bb9a9','amis')]:
        im,k=records[code]
        im.save(dest/(suffix+'.png'))
    # CTPK game-box and notification icons are raw RGB565 tiles in this release.
    cli=WORK/'outils'/'esrgan'/'realesrgan-ncnn-vulkan.exe'
    stats={}
    with (EXTRACT/'yw_a.fa').open('rb') as archive,(ANALYSIS/'yw_a.fa.tsv').open(encoding='utf8') as f:
        for name,offset,size in csv.reader(f,delimiter='\t'):
            if not name.endswith('.ctpk'):continue
            icon=Path(name).stem
            side=48 if icon=='boxicon' else 40
            assert int(size)==side*side*2
            archive.seek(int(offset))
            data=archive.read(int(size))
            im=decode(data,side,side,3).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGB')
            with tempfile.TemporaryDirectory(dir=BUILD) as d:
                im.save(d+'/src.png')
                subprocess.run([cli,'-i',d+'/src.png','-o',d+'/dest.png','-n','realesr-animevideov3','-s','4'],
                            check=True,capture_output=True,cwd=cli.parent)
                hd=Image.open(d+'/dest.png').convert('RGBA')
            assert hd.size==(4*side,4*side)
            hd.save(dest/(icon+'.png'))
            stats[icon]=dict(fichier=name,taille=side,sortie=side*4,empreinte=tex_hash(data))
    assert len(stats)==4
    (ANALYSIS/'icones.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf8')
    print(stats)
if __name__=='__main__':build()
