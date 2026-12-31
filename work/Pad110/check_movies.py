from pathlib import Path
import os,sys,io,zlib,numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'SingleROM/Kit/Builder'))
os.environ['Y3_WORK']=str(here)
from movies import HEADER,ENTRY,MAGIC,jpeg
count=before=after=0
for p in Path('D:/YoKaiWatch3-1080p/Packs').glob('*/yw3_evop_0103_*.yhv'):
    with p.open('rb') as f:
        magic,n,s=HEADER.unpack(f.read(HEADER.size))
        assert magic==MAGIC and s==ENTRY.size
        rows=list(ENTRY.iter_unpack(f.read(n*s)))
        for i in np.linspace(0,n-1,15,dtype=int):
            y,u,v,off,size,frame,part,crc=rows[i]
            f.seek(off)
            body=f.read(size)
            assert zlib.crc32(body)==crc
            image=Image.open(io.BytesIO(body))
            buf=io.BytesIO()
            image.save(buf,format='JPEG',quality=95,subsampling=0,optimize=False,progressive=False)
            new,check=jpeg(np.asarray(image),95)
            assert zlib.crc32(new)==check
            a=Image.open(io.BytesIO(buf.getvalue()))
            b=Image.open(io.BytesIO(new))
            assert a.size==b.size==(1600,960) and a.quantization==b.quantization and a.tobytes()==b.tobytes()
            count+=1
            before+=len(buf.getvalue())
            after+=len(new)
        print(p.name,'ok')
assert count==75
print('PASS',count,before,after,round(100*(1-after/before),2))
