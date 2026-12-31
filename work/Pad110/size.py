import zstandard as z,struct,io,os,time
from pathlib import Path
from PIL import Image,ImageChops
from collections import Counter
base=Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/Build Test/Assets')
stats=Counter()
de=z.ZstdDecompressor()
out=[(lv,z.ZstdCompressor(level=lv,write_checksum=True)) for lv in (5,8,11)]
for p in sorted(base.rglob('*.yhd')):
 if p.stat().st_size<25000000:continue
 with p.open('rb') as f:
  magic,n,s=struct.unpack('<8sII',f.read(16))
  rows=list(struct.iter_unpack('<QHHHHQII',f.read(n*s)))
  for r in rows[::max(n//15,1)]:
   f.seek(r[5]); raw=de.decompress(f.read(r[6]));stats['raw']+=len(raw);stats['old']+=r[6];stats['count']+=1
   for lv,c in out:
    t=time.monotonic(); block=c.compress(raw); stats['time'+str(lv)]+=time.monotonic()-t
    assert de.decompress(block)==raw
    stats[lv]+=len(block)
print(stats,flush=True)
for path in Path('D:/YoKaiWatch3-1080p/Packs').glob('*/yw3_evop_0103_*.yhv'):
 with path.open('rb') as f:
  magic,n,s=struct.unpack('<8sII',f.read(16))
  rows=list(struct.iter_unpack('<QQQQIIII',f.read(n*s)))
  old=new=0
  for r in rows[::max(n//12,1)]:
   f.seek(r[3]); src=Image.open(io.BytesIO(f.read(r[4])))
   dst=[]
   for flag in (False,True):
    b=io.BytesIO();src.save(b,format='JPEG',quality=95,subsampling=0,optimize=flag,progressive=False);dst.append(b.getvalue())
   assert Image.open(io.BytesIO(dst[0])).tobytes()==Image.open(io.BytesIO(dst[1])).tobytes()
   old+=len(dst[0]);new+=len(dst[1])
  print(path.name,old,new,round(100*(1-new/old),1))
