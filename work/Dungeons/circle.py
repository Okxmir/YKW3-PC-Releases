import sys,mmap,struct,re,collections,zlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'Reconstruction'),sys.argv[1]]
from codec import CALLBACK,dll,expand
from cart import read_romfs_tree,Region
from functools import lru_cache
import numpy as np

def arc_index(data):
 # list_archive reads a const buffer. A copy-on-write mapping of each 4 GiB
 # cartridge reserves that much pagefile on Windows even when it stays clean.
 view=np.frombuffer(data,dtype=np.uint8)
 entries=[]
 @CALLBACK
 def add(name,offset,length):
  entries.append((name.decode('cp932',errors='replace'),offset,length))
 if dll.list_archive(view.ctypes.data,view.nbytes,add)!=len(entries):
  raise ValueError('Table ARC0 invalide')
 return entries
@lru_cache(maxsize=2)
def openrom(path):
 f=open(path,'rb')
 m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
 u=lambda n:struct.unpack_from('<I',m,n)[0]
 base=u(0x120)*512
 assert m[base+0x18f]&4
 rom=base+u(base+0x1b0)*512
 assert m[rom:rom+4]==b'IVFC'
 block=1<<u(rom+0x34)
 start=rom+((96+u(rom+8)+block-1)//block)*block
 tree=dict((str(n),r) for n,r in read_romfs_tree(f,Region(start,struct.unpack_from('<Q',m,rom+0x44)[0])))
 return m,tree
import json
folder=Path(__file__).resolve().parent
folder.mkdir(exist_ok=True)
def loadrom(n):
 m,a=openrom(sys.argv[n]);data={}
 for k,v in a.items():
  if not k.endswith(('_a.fa','_lg_fr.fa','_lg_engb.fa')):continue
  entries=arc_index(memoryview(m)[v.offset:v.end])
  data.update({key:[v.offset+off,size] for key,off,size in entries})
 def get(k):
  off,size=data[k];return m[off:off+size]
 return data,get
def cfg(d):
 u=lambda off:struct.unpack_from('<I',d,off)[0]
 base=u(4)
 for i in range(u(24)):
  p=28+i*(8+4*d[32]);yield struct.unpack_from('<'+'I'*d[32],d,p+8),lambda offset:d[base+offset:d.index(b'\0',base+offset)].decode('utf8')
def places(get):
 return {fields[0]:string(fields[2]) for fields,string in cfg(get('data/res/text/system_text_fr.cfg.bin')) if fields[2]!=0xffffffff}
def maps(get):
 return {string(fields[9]):fields for fields,string in cfg(get('data/res/map/map_config.cfg.bin'))}
from inventory import xpck
def unpack(d):return {k:d[p:p+n] for k,p,n in xpck(d,0,len(d))}
a,f=loadrom(2);b,g=loadrom(3)
zone='t103d41'
r=unpack(f('data/res/map/t103d41/t103d41.pck'))
def pack(h,k):return unpack(h(f'data/res/map/{k}/{k}.pck'))
def cfgrows(d):
 i=16
 for j in range(struct.unpack_from('<I',d)[0]):
  key,num=struct.unpack_from('<IB',d,i)
  yield key,struct.unpack_from('<'+'I'*num,d,i+4+4*((num+19)//16)),i
  i+=4+4*((num+19)//16)+4*num
def desc(d):
 return [(hex(k),l,len(list(z)))for (k,l),z in __import__('itertools').groupby(cfgrows(d),key=lambda q:(q[0],len(q[1])))]

def u32(d,p=0):return struct.unpack_from('<I',d,p)[0]
def I(*v):return struct.pack('<'+'I'*len(v),*v)
def pad(blob,n=4,c=b'\0'):return bytes(blob)+c*(-len(blob)%n)
def raw(d):return pad(I(len(d)<<3)+d)
def crc(t):return zlib.crc32(t.encode('ascii') if isinstance(t,str) else t)
def lz(d):
 out=bytearray(I(len(d)*8+1))
 i=0
 while i<len(d):
  flag=len(out);out.append(0)
  for bit in range(7,-1,-1):
   if i>=len(d):break
   n=min(len(d)-i,18)
   while n>=3:
    j=d.rfind(d[i:i+n],max(0,i-4096),i)
    if j>=0:break
    n-=1
   if n>=3:
    out[flag]|=1<<bit
    out.extend(struct.pack('>H',(n-3)<<12|i-j-1));i+=n
   else:out.append(d[i]);i+=1
 assert expand(bytes(out))==d
 return pad(out)
def xp(files):
 names=bytearray();data=bytearray();rows=[]
 for name,v in sorted(files.items()):
  pos=len(data)//4;size=len(v)
  rows.append((crc(name),len(names),pos&65535,size&65535,pos>>16,size>>16))
  names+=name.encode('ascii')+b'\0'
  data+=v+bytes(4-len(v)%4)
 table=b''.join(struct.pack('<I3H2B',*r) for r in sorted(rows))
 names=lz(bytes(names))
 count=len(files)
 flags=(count-1).bit_length()<<12
 result=struct.pack('<4s6HI',b'XPCK',flags|count,5,5+count*3,5+count*3+len(names)//4,count*3,len(names)//4,len(data)//4)+table+names+data
 assert unpack(result)==files
 return result
def rebuild(d,records,strings=None,count=None):
 head=bytearray(d[:16]);orig=u32(d,4);length=u32(d,8)
 if strings is None:strings=d[orig:orig+length]
 body=pad(head+b''.join(records),16,b'\xff')
 hd=I(len(records),len(body),len(strings),u32(head,12) if count==None else count)
 return hd+body[16:]+pad(strings,16,b'\xff')+d[(orig+length+15)//16*16:]
def row(d,p,n):
 return d[p:p+4+4*((n+19)//16)+4*n]
def strings(d):return d[u32(d,4):u32(d,4)+u32(d,8)]
def mapcfg():
 d=g('data/res/map/map_config.cfg.bin')
 text=strings(d)
 out=[row(d,p,len(v)) for key,v,p in cfgrows(d)]
 extra=[zone,'t103b31']
 out[0]=out[0][:8]+I(u32(d,24)+len(extra))
 for key in extra:
  assert key not in maps(g)
  source=maps(f)[key]
  out.insert(-1,out[1][:8]+I(*source[:9],len(text),*source[10:]))
  text+=key.encode()+bytes(1)
 v=rebuild(d,out,text,u32(d,12)+len(extra))
 assert set(maps(lambda _:v))==set(maps(g))|set(extra)
 return v
