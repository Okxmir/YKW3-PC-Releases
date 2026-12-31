"""ROM-local texture production. The schedule holds identifiers and batch sizes, never source pixels."""
from pathlib import Path
import os,json,time,collections,shutil,hashlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
from codec import WORK,ANALYSIS
from cartridges import cle,orienter
from textures import RAW,HEADER,ENTRY,MAGIC,open_image,load_index,choose,compress
from details import choix
from places import Lieux
from sheets import entries
from portraits import process,index as groups
BASE=Path(__file__).resolve().parent
LANG=os.environ['Y3_LANGUAGE']
DEST=Path(os.environ['Y3_PACK'])
COMMON=DEST/'Common'
LOCAL=DEST/'Languages'/LANG
spec=json.loads((BASE/'schedule.json').read_text('utf8'))
def log(*a):print(*a,flush=True)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def cart():
 rows=list(load_index())
 count=spec['totals'][LANG]
 if len(rows)!=count:raise ValueError(('Wrong texture count',LANG,len(rows),count))
 index=ANALYSIS/'keys.txt'
 if index.exists():
  ids=index.read_text('ascii').splitlines()
  for r,key in zip(rows,ids,strict=True):r['gpu']=key
 else:
  with RAW.open('rb') as f:
   for r in rows:r['gpu']=orienter(f,r)
  index.write_text(''.join(i['gpu']+'\n' for i in rows),encoding='ascii')
 table={('%016x/%d/%d/%d'%cle(r)):r for r in rows}
 shared={key for n in spec['names']for _,batch in spec['rows'][n]for key in batch if not key.startswith('-')}
 if len(table)!=count or not shared<=table.keys() or len(shared)!=26122:raise ValueError('Texture schedule does not match the source')
 local={r['gpu']:r for k,r in table.items() if k not in shared}
 if len(local)+len(shared)!=len(table) or set(local)!=set(spec['rows'][LANG]):raise ValueError('Wrong language archive')
 return table,local
def batches(locale):
 if LANG=='en':
  for n in spec['names']:
   for group,batch in spec['rows'][n]:
    if any(k.startswith('-')for k in batch):yield group,[(k[1:] if k.startswith('-')else None)for k in batch],n
 else:
  p=collections.defaultdict(list)
  for k in spec['rows'][LANG]:
   r=locale[k]
   p[r['w'],r['h'],*choose(r)].append(k)
  for group,b in p.items():
   w,h=group[:2];step=max(1,min(48,380000//((w+36)*(h+36))))
   for i in range(0,len(b),step):yield group,b[i:i+step],'language'
import estimate
class Producer:
 def __init__(self,net):
  self.net=net
  self.table,self.locale=cart()
  self.rules=choix()
  self.profiles=groups()
  r=next(r for r in self.table.values() if r['name']=='fnt/ft_sml.xf/000.xi')
  with RAW.open('rb') as f:raw=open_image(f,r)
  self.map=Lieux(Image.fromarray(net.textures([raw],4,0.,'polices',True,[self.rule(r)])[0]))
 def rule(self,r):
  return self.rules.get((r['gpu'],r['w'],r['h']),0)
 def write(self,path,count,tasks,db):
  path.parent.mkdir(parents=True,exist_ok=True)
  if path.exists():
   with path.open('rb') as f:
    if len(entries(f))!=count:raise ValueError('Invalid file '+path.name)
   log('Ready',path.name,count);return
  pending=collections.deque()
  table=[]
  temp=path.with_suffix(path.suffix+'.building')
  start=time.monotonic()
  log('Building',path.name,count)
  with RAW.open('rb') as raw,temp.open('wb') as f,ThreadPoolExecutor(max_workers=4) as pool:
   def output():
    key,scale,job=pending.popleft()
    data,flags=job.result()
    table.append(ENTRY.pack(*key,scale,f.tell(),len(data),flags))
    f.write(data)
    if len(table)%200==0:
     log(path.name,len(table),'/',count)
     if shutil.disk_usage(path.parent).free<2*2**30:raise OSError('Not enough free space')
   f.write(HEADER.pack(MAGIC,count,ENTRY.size))
   f.write(bytes(count*ENTRY.size))
   stats=collections.Counter()
   for (w,h,scale,strength,kind),keys,cat in tasks:
    rows=[(None if not k or k.startswith('-') else db[k])for k in keys]
    first=next((r for r in rows if r),None)
    if first is None:continue
    # Keep the original grouping for deterministic GPU convolutions. Empty slots use
    # a duplicate from THIS ROM. A missing foreign image is never loaded or written.
    images=[open_image(raw,r or first)for r in rows]
    if any(im.size!=(w,h)for im in images):raise ValueError('Inconsistent dimensions')
    alpha=any(im.getextrema()[3][0]!=255 for im in images)
    masks=[self.rule(r or first)for r in rows]
    out=self.net.textures(images,scale,strength,kind,alpha,masks)
    self.rate.add(estimate.cost((w,h,scale,strength,kind),keys))
    for j,r in enumerate(rows):
     if r is None:continue
     if cat=='interface' and r['gpu'] in self.map.data:self.map.apply(r,out[j])
     if cat=='portraits' and r['name'] in self.profiles:
      process(self.profiles[r['name']],images[j],out[j],scale,self.net,strength,masks[j],stats)
     key=cle(r)
     pending.append((key,scale,pool.submit(compress,key,scale,out[j])))
     if len(pending)>8:output()
   while pending:output()
   if len(table)!=count:raise ValueError((path.name,'Incomplete',len(table),count))
   f.seek(HEADER.size);f.write(b''.join(table));f.flush();os.fsync(f.fileno())
  with temp.open('rb') as f:entries(f)
  temp.rename(path)
  log('Complete',path.name,len(table),round(time.monotonic()-start,1),'s')
 def build(self,only=None,movie_frames=0):
  jobs=[]
  if not only or 'language' in only:
   jobs.append((LOCAL/'Translation.yhd',len(self.locale),list(batches(self.locale)),self.locale))
  for n,filename in spec['names'].items():
   if only and n not in only:continue
   count=sum(1 for _,batch in spec['rows'][n]for k in batch if not k.startswith('-'))
   jobs.append((COMMON/(filename+'.yhd'),count,[(g,b,n)for g,b in spec['rows'][n]],self.table))
  total=sum(estimate.cost(g,batch) for path,_,tasks,_ in jobs if not path.exists()
            for g,batch,_ in tasks if any(k and not k.startswith('-') for k in batch))
  # Until video starts, use the same model's 400x240 input cost. The movie
  # encoder replaces this forecast with measured distinct frames per second.
  self.rate=estimate.Rate(total+movie_frames*(400+36)*(240+36))
  for pos,(path,count,tasks,db) in enumerate(jobs):
   log('@'+str(38+24*pos//len(jobs)),'Building HD textures',path.stem)
   self.write(path,count,tasks,db)
if __name__=='__main__':
 from enhance import Anime
 Producer(Anime()).build()
