import mmap,sys,re
sys.path.insert(0,'../../Reconstruction')
from codec import arc_index, expand
import struct,collections
f=open('../langues/fr/extrait/romfs/yw_a.fa','rb')
m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_COPY)
a={k:(o,n) for k,o,n in arc_index(m)}
def raw(k):
 o,n=a[k];return m[o:o+n]
def parts(x):return [expand(x[struct.unpack_from('<H',x,i)[0]*4:]) for i in [6,8,12,16,22]]
def sstr(d,i):return d[i:].split(b'\0')[0].decode('cp932','replace')
def seq(x):
 funcs,labs,code,vs,s=parts(x)
 va=list(struct.iter_unpack('<II',vs))
 acts=[(op,[(t,sstr(s,v) if t==24 else hex(v) if t==2 else v)for t,v in va[i:i+n]])for i,n,dst,op,u in struct.iter_unpack('<4HI',code)]
 return {sstr(s,off):acts[lo:hi]for off,fn,lo,hi,*_ in struct.iter_unpack('<II6HI',funcs)}

from pathlib import Path
import zlib
def mod(x,targets):
 f,l,c,v,s=map(bytearray,parts(x))
 for name,tab in targets.items():
  record,=[q for q in struct.iter_unpack('<II6HI',f) if sstr(s,q[0])==name]
  lo,hi=record[2:4]
  loop=lo+(4 if name=='RunQRInput' else 2)
  stop=hi-(3 if name=='RunQRInput' else 2)
  assert struct.unpack_from('<H',c,12*stop+6)[0]==13135
  keys=[(i,h) for i,(_,h,p) in enumerate(struct.iter_unpack('<III',l)) if loop<=p<stop]
  j,h=keys[0]
  struct.pack_into('<I',l,j*12+8,loop)
  def setop(p,op,vals=(),dst=1001):
   struct.pack_into('<4HI',c,p*12,len(v)//8,len(vals),dst,op,0)
   for t,y in vals:v.extend(struct.pack('<II',t,y))
  setop(loop,10)
  setop(loop+1,15116,[(1,0x424e4b31),(1,tab)])
  setop(loop+2,30,[(2,h),(4,1001)],1002)
  for p in range(loop+3,stop):setop(p,100,[(1,0)])
 out=bytearray(x[:32]);struct.pack_into('<H',out,18,len(v)//8)
 for i,b in zip((6,8,12,16,22),(f,l,c,v,s)):
  struct.pack_into('<H',out,i,len(out)//4);out+=struct.pack('<I',len(b)*8)+b+b'\0'*(-len(b)%4)
 assert list(map(bytes,(f,l,c,v,s)))==parts(bytes(out))
 return out
for zone in ('t101i27','t401i21','t101i29','t401i23'):
 k='seq/map/prog_map_'+zone+'.xq'
 out=Path('mods/00040000001d6900/romfs')/k
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(mod(raw(k),{'RunQRInput':0} if zone.endswith(('27','21')) else {'RunInputCode':0,'RunDownloadOrPassword':2}))
 print(out)


