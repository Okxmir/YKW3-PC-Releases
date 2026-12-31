import os,sys,struct,io,random,time,zlib
from pathlib import Path
import zstandard as z, numpy as np
from PIL import Image
here=Path(__file__).parent
packs=Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/Generated')
def source(kit):
 os.environ.update(Y3_WORK=str(here),Y3_PACK=str(packs),Y3_LANGUAGE='fr')
 sys.path.insert(0,str(here.parent/kit/'Kit/Builder'))
def film(n=12):
 for p in [*packs.glob('Common/*.yhv'),*packs.glob('Languages/fr/*.yhv')]:
  with p.open('rb') as f:
   _,num,sz=struct.unpack('<8sII',f.read(16))
   rows=list(struct.iter_unpack('<QQQQIIII',f.read(num*sz)))
   for i in np.linspace(0,num-1,n,dtype=int):
    *_,off,size,idx,part,crc=rows[i]
    f.seek(off);data=f.read(size)
    assert zlib.crc32(data)==crc
    yield np.asarray(Image.open(io.BytesIO(data)).convert('RGB')),size
def textures(factor=120):
 rng=random.Random(44)
 for p in sorted(packs.glob('Common/*.yhd'))+[packs/'Languages/fr/Translation.yhd']:
  with p.open('rb') as f:
   _,n,sz=struct.unpack('<8sII',f.read(16))
   rows=list(struct.iter_unpack('<QHHHHQII',f.read(n*sz)))
   for r in rng.sample(rows,max(1,round(n/factor))):
    k,w,h,fmt,s,off,size,flag=r
    assert flag==1
    f.seek(off);data=f.read(size)
    raw=z.ZstdDecompressor().decompress(data)
    px=np.cumsum(np.frombuffer(raw,'u1').reshape(h*s,w*s,4),axis=0,dtype=np.uint8).transpose(1,0,2).copy()
    yield r,px,data
if __name__=='__main__':
 source('Release116')
 import textures as tx,movies
 total=0
 for r,px,data in textures(600):
  body,flag=tx.compress(r[:4],r[4],px)
  assert flag==1 and z.ZstdDecompressor().decompress(body)==z.ZstdDecompressor().decompress(data)
  total+=len(body)
 print('texture verified',total)
 sz=np.zeros(6,dtype=np.int64)
 for im,orig in film():
  data,crc=movies.jpeg(im,95)
  ref=np.asarray(Image.open(io.BytesIO(data)))
  uniform=(ref[:,:,0]==ref[:,:,1]).all() and (ref[:,:,1]==ref[:,:,2]).all()
  const=(ref.reshape(120,8,200,8,3)==ref[::8,::8][:,None,:,None,:]).all(axis=(1,3,4)).sum()
  sz+=[orig,len(data),len(z.ZstdCompressor(level=1).compress(data)),uniform,const,24000]
 print('film',sz)
