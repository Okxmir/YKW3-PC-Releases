"""Private, offline build from both supplied cartridges.

Resources are deltas against the player's YW3 archive. Only the matching
language stream is applied. No .3ds, save, full archive, engine or HD pack
goes into the launcher. New content includes material imported from YW2,
so these development resources stay entirely outside the public kit.
"""
import gzip, io
from audit import *
from labarc import pieces

def copy_runs(new,old,offset):
 # Index the original file at a small fixed stride. A shifted text or event
 # table can still reuse the body of the file after inserting new records.
 step=24
 if old==new:
  if len(old):yield offset,len(old)
  return
 index={}
 for i in range(0,len(old)-step+1,step):
  key=old[i:i+step]
  if key not in index:index[key]=i
 q=0;begin=0
 while q+step<=len(new):
  found=index.get(new[q:q+step])
  if found is None:
   q+=1;continue
  while q>begin and found>0 and new[q-1]==old[found-1]:
   q-=1;found-=1
  if begin<q:yield new[begin:q]
  size=step
  while new[q+size:q+size+128]==old[found+size:found+size+128] and q+size+128<=len(new):size+=128
  while q+size<len(new) and found+size<len(old) and new[q+size]==old[found+size]:size+=1
  yield offset+found,size
  q+=size;begin=q
 if begin<len(new):yield new[begin:]

def package(edits,which):
 mm,tree=openrom(sys.argv[3])
 r=tree[which]
 head,start,length,tail=pieces(edits,which)
 src=memoryview(mm)[r.offset:r.end]
 v=memoryview(tail)
 raw=io.BytesIO()
 digest=hashlib.sha256()
 length_out=0;read_bytes=0
 def add(op):
  nonlocal length_out,read_bytes
  if isinstance(op,tuple):
   at,n=op
   assert at>=0 and 0<n and at+n<=r.size
   raw.write(struct.pack('<iq',-n,at));content=src[at:at+n]
   read_bytes+=n
  else:
   if not op:return
   raw.write(struct.pack('<i',len(op)));raw.write(op);content=op
  digest.update(content)
  length_out+=len(content)
 add(head);add((start-r.offset,length))
 original={k:(p,n)for k,p,n in arc_index(src)}
 # The writer appends replacements consecutively, in directory order, after
 # the unchanged body. Retain the padding and verify each extraction.
 ordered=collections.defaultdict(list)
 for name in edits:ordered[name.rsplit('/',1)[0]].append(name)
 cursor=0
 for group in ordered.values():
  for path in group:
   data=edits[path]
   assert v[cursor:cursor+len(data)]==data,path
   if path in original:
    pos,n=original[path]
    for op in copy_runs(data,bytes(src[pos:pos+n]),pos):add(op)
   else:add(data)
   cursor+=len(data)
   extra=(-cursor)%4
   if extra:add(v[cursor:cursor+extra]);cursor+=extra
 assert cursor==len(tail)
 assert length_out==len(head)+length+len(tail)
 raw.write(struct.pack('<i',0))
 expected=hashlib.sha256(head)
 expected.update(src[start-r.offset:]);expected.update(tail)
 assert digest.digest()==expected.digest()
 header=struct.pack('<8sQQ32s',b'Y3LIMB02',r.size,length_out,digest.digest())
 packed=gzip.compress(header+raw.getvalue(),compresslevel=7,mtime=0)
 return packed,dict(offset=r.offset,source_size=r.size,size=length_out,hash=digest.hexdigest(),
                   packed=len(packed),sha256=hashlib.sha256(packed).hexdigest(),
                   copy_bytes=read_bytes,paths=len(edits))

def write_build(folder):
 if not __debug__:raise RuntimeError('Required checks were disabled')
 folder.mkdir(exist_ok=True,parents=True)
 e,l=current()
 report=verify(e,l)
 import check_locale
 check_locale.verify()
 for stream,edits,name in [('common',e,'yw_a.fa'),(LANG,l,'yw_lg_'+LANG+'.fa')]:
  data,info=package(edits,name)
  path=folder/(stream+'.gz')
  if stream=='common' and path.exists():
   assert data==path.read_bytes(),'Unexpected differences between localized common patches'
  else:
   with path.open('xb') as w:w.write(data)
  report['shared_patch' if stream=='common' else 'language_patch']=info
  print(LANG,stream,'patch',len(data),'bytes, local output',info['size'],'copied',info['copy_bytes'],flush=True)
 with (folder/(LANG+'.json')).open('x',encoding='utf8') as w:
  json.dump(report,w,indent=2,ensure_ascii=False)
if __name__=='__main__':write_build(Path(sys.argv[4]))