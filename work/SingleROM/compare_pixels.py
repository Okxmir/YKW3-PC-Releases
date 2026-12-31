from pathlib import Path
import zstandard as zstd,struct,zlib,numpy as np,sys,json
root=Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/Generated')
s=Path('work/SingleROM/Proof')
def patch(path):
 d=path.read_bytes()
 _,n,l=struct.unpack_from('<8sII',d)
 b=zstd.ZstdDecompressor().decompress(d[16:])
 result=[];i=0
 for _ in range(n):
  row=struct.unpack_from('<Q8HII',b,i);i+=l
  end=i+row[-3]*row[-4]*4
  result.append((row,b[i:end]));i=end
 return result
for lg in ('fr','en','it','de','es'):
 ref=Path('work/langues/separes/Langues')/lg/'Enseignes.yhp'
 loc=(root if lg=='fr'else s)/'Languages'/lg/'Graphics.yhp'
 if not loc.exists():continue
 a,b=patch(ref),patch(loc)
 print(lg,len(a),len(b))
 for i,((r,x),(t,y))in enumerate(zip(a,b)):
  if r!=t or x!=y:
   d=np.abs(np.frombuffer(x,'u1').astype('i2')-np.frombuffer(y,'u1'))
   print(i,'%016x'%r[0],r[5:9],np.count_nonzero(d),round(d.mean(),4),d.max())
for p in root.rglob('*.yhv*'):
 name=p.name.split('.yhv')[0]+'.yhv'
 d=Path('work/langues/separes')/('Langues/fr' if name.endswith('_fr.yhv')else 'Commun')
 if p.stat().st_size<16:continue
 with (d/name).open('rb') as f,p.open('rb') as g:
  h,n,l=struct.unpack('<8sII',f.read(16))
  g.seek(16+n*l)
  entries=[struct.unpack('<QQQQIIII',f.read(l))for i in range(n)]
  seq=entries[:18]
  print(name,p.stat().st_size,sum(row[-1]==zlib.crc32(g.read(row[4]))for row in seq))
