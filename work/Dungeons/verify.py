"""Cross-check the source floor against the exact runtime resources."""
from import_zone import *
d=expand(g('data/map/t103d41/t103d41.xcl'))
verts=list(struct.iter_unpack('<3f',d[164:164+4212]));tris=list(struct.iter_unpack('<6H',d[164+4212:164+8376]))
polys=[([tuple(round(b,2)for b in verts[q]) for q in t[:3]],t[3:])for t in tris]
def norm(t):return tuple(sorted(tuple(a for a in x)for x in t))
u=unpack(f('data/map/t103d41/t103d41.xc'))
for k,v in sorted(u.items()):
 if not k.endswith('.prm') or not b't103d41cl.' in v:continue
 name=v[u32(v,48):].split(b'\0')[0]
 vstart=84;data=expand(v[vstart+struct.unpack_from('<H',v,vstart+8)[0]:])
 idx=64+u32(v,76)

 vs=list(struct.iter_unpack('<3f',data));inds=list(struct.iter_unpack('<3H',expand(v[idx+12:])))
 group=int(k[:3])-18
 src=collections.Counter(norm([vs[i]for i in tri])for tri in inds)
 dst=collections.Counter(norm([verts[i]for i in t[:3]]) for t in tris if t[4]==group)

 assert src==dst, (k,group)
assert len(tris)==347
print('Matched all 347 collision triangles, 14 groups, exact vertex coordinates')
edits=files(False)
assert not any('t102g00' in k or 'warp_config' in k for k in edits)
assert edits['data/map/t103d41/t103d41.xc']==f('data/map/t103d41/t103d41.xc')
for scene,other in [('t103g00','t103i33'),('t103i33','t103d41')]:
 for h in (f,g):
  layout=pack(h,scene)[scene+'_layout.bin']
  val=next(v for l,v,p in cfgrows(layout) if v and v[0]==crc('MJ_'+scene+'_'+other))
  if h==f:expected=val
  else:assert val==expected
base=unpack(edits['data/res/map/t103d41/t103d41.pck'])
new=base[zone+'_enc_0.01.cfg.bin']
old=r[zone+'_enc_0.03a.cfg.bin']
def values(d,typ):return [v for k,v,p in cfgrows(d) if k==typ]
assert values(old,0xbf503a9c)==values(new,0xbf503a9c)
squads=values(old,0xbf503a9c)
assert len(squads)==6
actors=values(old,0xc1f27b1b)
assert len(actors)==16 and [(local_ids[v[0]],*v[1:]) for v in actors]==[v[:7]for v in values(new,0xc1f27b1b)]
loc=lambda d:[v[:6]for v in values(d,0x9961dace)]
assert loc(spawns())==loc(r[zone+'_enc_pos.cfg.bin'])
for path,d in parameters().items():
 kind=list(cfgrows(d))[1][0]
 prev=values(g(path),kind)
 new=values(d,kind)
 assert new[:-3]==prev and {v[0]for v in new[-3:]}==set(local_ids.values())
 if kind==0x4bc0a14a:
  stats={v[0]:v for v in new}
  for v in values(f('data/res/character/chara_param_0.03a.cfg.bin'),kind):
   if v[0] in species:assert stats[local_ids[v[0]]][5:15]==v[2:12]
print('Original tunnel, entrance, 6 formations, 16 records, 3 spawn points and 3 isolated stat rows verified')
for path,src in (('yw_a.fa',edits),('yw_lg_fr.fa',localize())):
 with (Path(sys.argv[4])/path).open('rb') as fb:
  with mmap.mmap(fb.fileno(),0,access=mmap.ACCESS_COPY) as data:
   index={k:(p,n)for k,p,n in arc_index(data)}
   for k,v in src.items():
    p,n=index[k];assert data[p:p+n]==v,k
   for k in ['data/map/t102g00/mapenv.pck','data/res/map/t102g00/t102g00.pck','data/res/map/warp_config_0.01b.cfg.bin','data/res/map/t103g00/t103g00.pck']:
    if k in index:
     p,n=index[k];assert data[p:p+n]==g(k),k
print('Verified test-free route in the playable build')
