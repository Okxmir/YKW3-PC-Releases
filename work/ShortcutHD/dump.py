from pathlib import Path
import struct,zstandard as z,numpy as np,zlib
from PIL import Image
root=Path('D:/YoKaiWatch3-1080p/Verifications')
out=Path(__file__).parent
header=struct.Struct('<8sII')
entry=struct.Struct('<QHHHHQII')
reg=struct.Struct('<Q8HII')
codes=set(int(h,16) for h in 'db1482cb57756bda 144b14858c60b24a b348df6650ab8e47 113189156411ba86 833402ccee0d4d92 9d29518f002ec449'.split())
for lang in ['fr','en','it','de','es']:
 base=root/('YKW3-1.0.4/Assets' if lang=='fr' else 'SingleROM/Other')/'Languages'/lang
 f=(base/'Graphics.yhp').read_bytes()
 tag,n,stride=header.unpack_from(f)
 data=z.ZstdDecompressor().decompress(f[16:]);pos=0;parts={}
 for i in range(n):
  code,tw,th,fmt,k,x,y,w,h,crc,chk=reg.unpack_from(data,pos)
  pos+=stride
  if code in codes or (tw==th==64 and fmt==0 and w==h==192):
   parts.setdefault(code,[]).append((x,y,w,h,crc,pos))
   codes.add(code)
  pos+=w*h*4
 for p in [base/'Translation.yhd',*list((root/'YKW3-1.0.4/Assets/Common').glob('*.yhd'))]:
  with p.open('rb') as f:
   tag,n,stride=header.unpack(f.read(16))
   for row in entry.iter_unpack(f.read(n*stride)):
    key,w,h,fmt,k,off,size,flag=row
    if key not in codes:continue
    print(lang,p.stem,hex(key),w,h,fmt,k,len(parts.get(key,[])))
    f.seek(off);a=np.frombuffer(z.ZstdDecompressor().decompress(f.read(size)),np.uint8)
    if flag==2:a=a.reshape(4,-1).T
    img=np.cumsum(a.reshape(h*k,w*k,4),axis=0,dtype=np.uint8)
    for x,y,r,s,crc,b in parts.get(key,[]):
     row=img[x:x+r,y:y+s]
     assert zlib.crc32(row.tobytes())==crc
     row[:]=np.frombuffer(data,np.uint8,r*s*4,b).reshape(r,s,4)
    name=out/f'{lang}-{key:x}'
    img.tofile(name.with_suffix('.rgba'))
    Image.fromarray(img.transpose(1,0,2)).save(name.with_suffix('.png'))
