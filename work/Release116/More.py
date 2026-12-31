import json,os,hashlib,collections
m=json.load(open('C.json'))
files=collections.defaultdict(list);cache={}
for f,s in m['large']:
 if f.endswith('.fa') and os.path.exists(f) and s>1e9:
  k=os.stat(f).st_ino
  if k not in cache:
   with open(f,'rb') as r: cache[k]=hashlib.file_digest(r,'sha256').hexdigest()
  files[cache[k]].append(os.path.relpath(f,'../..'))
for d,g in files.items():
 if len(g)>1:print(g)
