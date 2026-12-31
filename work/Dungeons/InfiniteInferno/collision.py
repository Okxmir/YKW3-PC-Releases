from reference import *
def phys(k):
 d=expand(g('data/map/'+k+'/'+k+'.xcl'))
 off=u32(d,8)
 v,t=struct.unpack_from('<HH',d,80)
 assert v*12==u32(d,76) and u32(d,84)==12*(v+t)
 points=list(struct.iter_unpack('<3f',d[off:off+v*12]))
 tri=list(struct.iter_unpack('<6H',d[off+v*12:off+(v+t)*12]))
 sets=[struct.unpack_from('<III',d,off+u32(d,108)+i*12)for i in range(u32(d,104))]
 return d,points,tri,sets
def geometry(k):
 for j,v in sorted(unpack(f('data/map/'+k+'/'+k+'.xc')).items()):
  if not j.endswith('.prm'):continue
  name=rdstr(v,u32(v,48))
  if not name.startswith(k+'cl'):continue
  data=expand(v[84+struct.unpack_from('<H',v,92)[0]:])
  idx=64+u32(v,76)
  vs=list(struct.iter_unpack('<3f',data));inds=list(struct.iter_unpack('<3H',expand(v[idx+12:])))
  yield name,vs,inds
def compare(k,verbose=False):
 _,verts,tri,groups=phys(k);names={u[0]:i for i,u in enumerate(groups)}
 norm=lambda t:tuple(sorted(t))
 hit=set()
 for name,vs,ts in geometry(k):
  idx=names[crc(name)]
  src=collections.Counter(norm([vs[t]for t in s])for s in ts)
  dst=collections.Counter(norm([verts[i]for i in t[:3]]) for t in tri if t[4]==idx)
  assert src==dst,(k,name,idx,len(src),len(dst))
  hit.add(idx)
  if verbose:
   print(idx,name[len(k):],set(t[3]for t in tri if t[4]==idx),len(ts),[(round(min(x),1),round(max(x),1)) for x in zip(*vs)])
 assert hit==set(range(len(groups)))
 return len(verts),len(tri),len(groups)
if __name__=='__main__':
 for k in ALL:print(k,compare(k,k in sys.argv))


def compatible(k,coalesce=True):
 # Each sector has four inclusive pairs of offsets into its list of triangles.
 # YKW3 checks the third pair for player walls. In these legacy sectors the
 # vertical faces are split between the second and third pairs, consecutively.
 d,vs,tr,gs=phys(k);out=bytearray(d);off=u32(d,8)
 primary,secondary=[next((i for i,s in enumerate(gs) if s[0]==crc(k+'cl.swcl01-'+tail)),None) for tail in ('','01')]
 if coalesce and primary is not None:
  assert secondary is not None
  for i,t in enumerate(tr):
   if t[4]==secondary:struct.pack_into('<H',out,off+u32(d,76)+12*i+8,primary)
 table,nrows,grid,count,fs=struct.unpack_from('<5I',d,112)
 touched=set()
 for i in range(count):
  start,num,ref=struct.unpack_from('<HHi',d,off+grid+8*i)
  if not num:continue
  pp=off+fs+2*start
  ids=list(struct.unpack_from('<'+'H'*num,d,pp))
  where=off+table+16*ref
  bounds=list(struct.unpack_from('<8H',d,where))
  if bounds[2]==0xffff:continue
  assert bounds[4]==0xffff or bounds[4]==bounds[3]+1
  for t in ids[bounds[2]:bounds[3]+1]:
   (x,y,z),(u,v,w),(a0,b0,c0)=[vs[s] for s in tr[t][:3]]
   assert abs((u-x)*(c0-z)-(w-z)*(a0-x))<1, (k,t)
   touched.add(t)
  hi=bounds[5] if bounds[4]!=0xffff else bounds[3]
  struct.pack_into('<4H',out,where+4,0xffff,0xffff,bounds[2],hi)
 if k in FLOORS:assert len(touched)==(118,222,200,244,156,166,170,34)[FLOORS.index(k)]
 return raw(bytes(out))
