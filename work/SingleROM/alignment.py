from pathlib import Path
import zstandard as zstd,struct,zlib,numpy as np,sys,json,base64,hashlib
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

tables={}
for lg in ('fr','en','it','de','es'):
 ref=Path('work/langues/separes/Langues')/lg/'Enseignes.yhp'
 loc=(root if lg=='fr'else s)/'Languages'/lg/'Graphics.yhp'
 a,b=patch(ref),patch(loc)
 rules={}
 assert len(a)==len(b)
 for i,((r,x),(t,y))in enumerate(zip(a,b)):
  if x==y:continue
  assert r[:-1]==t[:-1] and r[5:9]in [(832,480,248,208),(0,192,576,96)]
  diff=np.subtract(np.frombuffer(x,'u1'),np.frombuffer(y,'u1'),dtype='i2')
  ids=np.flatnonzero(diff)
  assert len(ids)<.08*len(diff)
  offsets=np.diff(np.r_[-1,ids]).astype('<u4')
  shifts=diff[ids].astype('<i2')
  rule=offsets.tobytes()+shifts.tobytes()
  rules[str(i)]=dict(source=hashlib.sha256(y).hexdigest(),target=hashlib.sha256(x).hexdigest(),count=len(ids),offsets=base64.b64encode(zlib.compress(rule,9)).decode('ascii'))
  print(lg,i,len(ids),len(zlib.compress(rule,9)))
 assert len(rules)<=2
 tables[lg]=rules
Path('work/SingleROM/Kit/Builder/alignment.json').write_text(json.dumps(tables,separators=(',',':')),encoding='ascii')
