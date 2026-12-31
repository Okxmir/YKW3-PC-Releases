from pathlib import Path
import sys,json,collections,zlib,hashlib
sys.path.insert(0,'Reconstruction')
from editions import *
from check_locations import entries
from collections import defaultdict, Counter
dest=ROOT/'work/SingleROM/Kit/Builder'
def save(n,d):
 data=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
 p=dest/n
 if not p.exists() or p.read_bytes()!=data:p.write_bytes(data)
paths=dict(zip(tx.ORDER,'Labels Interface Characters Portraits Yokai Medals Items Illustrations Events Accessories Effects Fonts Other Scenery'.split()))
def layout():
 ref=tx.candidates()
 common=set()
 for cat in paths:
  with (SPLIT/'Commun'/(cat+'.yhd')).open('rb') as f:common.update(r[:4] for r in entries(f))
 assert len(common)==26122
 rows={};totals={}
 for lg in CODES:
  data=index(lg)
  if lg=='en':assert set(data)==set(ref)
  assert common<=data.keys()
  totals[lg]=len(data)
  if lg=='en':
   for cat in paths:
    grouped=defaultdict(list)
    for k,r in ref.items():
     if r['cat']!=cat:continue
     grouped[r['w'],r['h'],*tx.choose(r)].append((k,r))
    todo=[]
    for group,records in sorted(grouped.items(),key=lambda g:-g[0][0]*g[0][1]):
     w,h,*_=group
     batch=max(1,min(48,380000//((w+36)*(h+36))))
     for j in range(0,len(records),batch):
      part=records[j:j+batch]
      todo.append([group,[(('%016x/%d/%d/%d'%k) if k in common else '-'+r['gpu'])for k,r in part]])
    rows[cat]=todo
    with (SPLIT/'Commun'/(cat+'.yhd')).open('rb') as f:assert [('%016x/%d/%d/%d'%r[:4]) for r in entries(f)]==[k for group,b in todo for k in b if not k.startswith('-')],cat
  keys={r['gpu'] for k,r in data.items() if k not in common}
  assert len(keys)==len(data)-len(common)
  with (SPLIT/'Langues'/lg/'Traduction.yhd').open('rb')as f:seq=['%016x'%r[0]for r in entries(f)]
  assert set(seq)==keys
  assert len(set(data))==len(data)
  rows[lg]=seq
  print(lg,len(seq))
 save('schedule.json',dict(names=paths,rows=rows,totals=totals))
layout()
from eu_adjustments import ref,correspond,limites,load_patch,FILE
from signs import HEADER,ROW
import zstandard as zstd
from integrate_instruments import traduire
from language_roles import couples
def overlays():
 plans={}
 for lg in CODES:
  links=correspond(lg)
  target={r['gpu']for r in index(lg).values()}
  for h in ('9f2840c242dda948','d69531203f08d314','da0db3d8a03f6c4a','45beca816b589dd8'):
   d={r['gpu'] for _,r,e in couples(lg) if e['gpu']==h}
   if len(d)==1:links[h]=[{'gpu':next(iter(d))}]
  ev={}
  for i,m in enumerate(ref):
   h=m['empreinte']
   for r in links[h]:
    code=r['gpu']
    for j,z in enumerate(m['zones']):
     rect=z['rectangle']
     x,y,u,v=limites(lg,i,j,rect)if code!=h else rect
     ev.setdefault((code,x,y,u-x,v-y),(i,j))
  hd=SPLIT/'Langues'/lg/FILE
  raw=hd.read_bytes()
  magic,n,stride=HEADER.unpack_from(raw)
  data=zstd.ZstdDecompressor().decompress(raw[HEADER.size:])
  current=[];pos=0;different=Counter()
  for a in range(n):
   *key,x,y,w,h,oldcrc,crc=ROW.unpack_from(data,pos)
   pos+=stride+w*h*4
   dst='%016x'%key[0]
   assert dst in target
   if a>=n-30:continue
   if lg!='en'and a>=n-32:continue
   i,j=ev[dst,x,y,w,h]
   same=lg=='en'or en[(i,j)]==crc
   if not same:different[i]+=1
   current.append([i,j,dst,x,y,w,h,same,crc])
  assert pos==len(data)
  if lg=='en':en={(i,j):crc for i,j,*_,crc in current}
  imgs={k:'%016x'%v[0]for k,v in traduire(lg).items()}
  for h in ('9f2840c242dda948','d69531203f08d314','da0db3d8a03f6c4a','45beca816b589dd8'):
   imgs[h]=links[h][0]['gpu']if links.get(h) else h
   assert imgs[h] in target
  print(lg,len(current),sum(different.values()),imgs['9f2840c242dda948'],imgs['da0db3d8a03f6c4a'])
  plans[lg]=dict(patches=current,roles=imgs)
 save('layout.json',dict(roles=[m['empreinte']for m in ref],editions=plans))
overlays()
