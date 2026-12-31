"""Rebuild language-dependent lettering and isolated original HUD cells."""
from collections import defaultdict
import os,zlib,json
import numpy as np
import zstandard as zstd
from sheets import police,entries
from overlays import load_pixels,apply_patch,load_patch,HEADER,ROW,MAGIC,LIMIT
from render import COMMON,LOCAL,LANG,BASE,log
from signs import recipes
from panels import finitions
from localized import dessiner,mots_objets
from instruments import LIVRE,nom_livre,tuiles
from navigation import tuiles_plan,REPERES,DESTINATION
def build():
 config=json.loads((BASE/'layout.json').read_text('utf8'))
 plan=config['editions'][LANG]
 roles=config['roles']
 target=LOCAL/'Graphics.yhp'
 images={}
 def image(k):
  if k not in images:
   file,row=db[k]
   with file.open('rb') as f:images[k]=row[:5],load_pixels(f,row)
  return images[k]
 db={}
 need={REPERES,DESTINATION}|set(plan['roles'].values())|{v[2]for v in plan['patches']}
 for file in [*sorted(COMMON.glob('*.yhd')),LOCAL/'Translation.yhd']:
  with file.open('rb') as f:
   for row in entries(f):
    code='%016x'%row[0]
    if code in need:
     if code in db:raise ValueError(code)
     db[code]=(file,row)
 if not need<=db.keys():raise ValueError(('Missing artwork',sorted(need-db.keys())))
 jobs=defaultdict(list)
 log('Rendering text and interface')
 for code,rect,_,fn in [*recipes(police(COMMON)),*finitions(COMMON,{})]:
  for key in code.split():jobs[key].append((rect,fn))
 data=bytearray()
 count=0
 table=json.loads((BASE/'alignment.json').read_text('ascii'))[LANG]
 def align(tile,ordinal):
  # Correct only measured color drift at the edge of text shared by several
  # editions. Offsets are meaningful solely for the exact local render.
  import base64,hashlib
  rule=table.get(str(ordinal))
  if not rule or hashlib.sha256(tile.tobytes()).hexdigest()!=rule['source']:return tile
  n=rule['count']
  if not 0<n<=tile.size*.08:raise ValueError('Invalid alignment size')
  settings=zlib.decompress(base64.b64decode(rule['offsets'],validate=True))
  if len(settings)!=n*6:raise ValueError('Invalid alignment data')
  ix=np.cumsum(np.frombuffer(settings,'<u4',n),dtype=np.int64)-1
  if ix[0]<0 or ix[-1]>=tile.size or (np.diff(ix)<=0).any():raise ValueError('Invalid alignment positions')
  out=tile.copy()
  vals=out.flat[ix].astype('i2')+np.frombuffer(settings,'<i2',n,4*n)
  if vals.min()<0 or vals.max()>255:raise ValueError('Invalid adjustment')
  out.flat[ix]=vals.astype('u1')
  if hashlib.sha256(out.tobytes()).hexdigest()!=rule['target']:raise ValueError('Invalid alignment result')
  return out
 diffs=[]
 amended={}
 def add(k,x,y,part,expected=None):
  nonlocal count
  part=align(part,count)
  key,pix=image(k)
  if part.dtype!=np.uint8:raise ValueError('Pixel format')
  w,h,_=part.shape
  old=pix[x:x+w,y:y+h]
  if old.shape!=part.shape:raise ValueError((k,old.shape,part.shape))
  out=part.tobytes()
  crc=zlib.crc32(out)
  if expected is not None and crc!=expected:diffs.append((count,k,x,y,crc,expected))
  data.extend(ROW.pack(*key,x,y,w,h,zlib.crc32(old.tobytes()),crc))
  data.extend(out)
  count+=1
  if k in plan['roles'].values():
   if k not in amended:amended[k]=pix.copy()
   amended[k][x:x+w,y:y+h]=part
 def mapkey(code):return plan['roles'].get(code,code)
 def edited(code):
  k=mapkey(code)
  return (amended[k]if k in amended else image(k)[1]).transpose(1,0,2)
 for i,j,k,x,y,w,h,reuse,crc in plan['patches']:
  old=image(k)[1][x:x+w,y:y+h].transpose(1,0,2).copy()
  if reuse:
   rect,fn=jobs[roles[i]][j]
   if list(map(lambda v:round(v*db[k][1][4]),rect))!=[x,y,x+w,y+h]:raise ValueError((i,j,'Geometry'))
   new=fn(old)
  else:new=dessiner(LANG,i,j,old)
  if new is None or new.shape!=old.shape:raise ValueError((i,j,'Region'))
  add(k,x,y,new.transpose(1,0,2),crc)
 if LANG!='en':
  legend,service=mots_objets(LANG,edited('da0db3d8a03f6c4a'),edited('45beca816b589dd8'),edited('9f2840c242dda948'))
  add(mapkey('9f2840c242dda948'),832,480,legend.transpose(1,0,2))
  add(mapkey('d69531203f08d314'),0,876,service.transpose(1,0,2))
 for code,x,y,_,tile in [*tuiles(LANG),*tuiles_plan(LANG)]:
  add(mapkey(code),4*x,4*y,tile.transpose(1,0,2))
 add(mapkey(LIVRE),384,448,nom_livre(LANG).result().transpose(1,0,2))
 if len(data)>LIMIT or count!=len(plan['patches'])+(30 if LANG=='en'else 32):raise ValueError('Incomplete graphics')
 tmp=target.with_suffix('.partial')
 tmp.write_bytes(HEADER.pack(MAGIC,count,ROW.size)+zstd.ZstdCompressor(level=12,write_checksum=True).compress(data))
 from codec import WORK
 import pad
 pad.refresh(tmp,WORK,LANG)
 checked=load_patch(tmp)
 for key,parts in checked.items():
  expected,pix=image('%016x'%key[0])
  if key!=expected:raise ValueError('Wrong surface')
  apply_patch(pix.copy(),parts)
 log('UI regions',count,'differences',len(diffs),diffs[:6])
 if target.exists():raise FileExistsError(target)
 tmp.rename(target)
 return count
if __name__=='__main__':build()
