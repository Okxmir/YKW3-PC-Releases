import os,re,json,hashlib,stat,sys,collections,shutil
from pathlib import Path
base=Path(__file__).resolve().parents[2]
assert base==Path(r'C:\Y3src')
def candidate(f):
 x=f.relative_to(base).as_posix()
 if re.fullmatch(r'work/(?:qualite/(?:dessins|enseignes|lieux)\d+|essais/(?:accent|bascule|correction|reparation|(?:en|fr|de)?[Tt]ls|frClic)\d+[ab]?|langues/instruments(?:15[0-9]|16[0-2]))/(?:[^/]+/)*[^/]+\.(yhd|yhv|yvc|yht)',x): return True
 return bool(re.fullmatch(r'work/(?:Release11[23]/QA/(?:Actual|Battle|Camp|Repro|Skin|Player|Trade|Vanilla)/(?:Host|Join)/Game|BlastersStage/Coop/(?:Host|Join)/Game|Performance106/Cache/BossFix0[123])/Data/mods/00040000001d6[89]00/romfs/yw_(?:a|lg_(?:fr|en))\.fa',x))
def checked(f):
 assert f.is_relative_to(base) and f.resolve()==f
 cur=f
 while cur != base:
  s=cur.lstat()
  assert s.st_file_attributes&1024==0
  cur=cur.parent
 st=f.stat()
 assert stat.S_ISREG(st.st_mode)
 return st.st_ino,st.st_size,st.st_mtime_ns
def digest(f):
 with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
plan=Path(__file__).with_name('duplicates.json')
if len(sys.argv)==1:
 files=collections.defaultdict(list)
 for root,dirs,names in os.walk(base):
  dirs[:]=[d for d in dirs if not ((Path(root)/d).lstat().st_file_attributes&1024)]
  for name in names:
   f=Path(root)/name
   if f.suffix.lower() not in ('.yhd','.yhv','.yvc','.yht','.fa') or f.lstat().st_file_attributes&1024:continue
   files[name,f.stat().st_size].append(f)
 rows=[]; hashes={}
 for k,paths in files.items():
  if len(paths)<2 or not any(map(candidate,paths)):continue
  byhash={}
  for p in sorted(paths,key=lambda p:(candidate(p),len(str(p)),str(p))):
   values=checked(p)
   if values not in hashes:hashes[values]=digest(p)
   h=hashes[values]
   if h in byhash and candidate(p):
    ref=byhash[h]
    rows.append([str(p),str(ref),values,checked(ref),h])
   else:byhash[h]=p
 plan.write_text(json.dumps(rows,indent=1))
 counts=collections.Counter(tuple(v) for f,g,v,b,h in rows)
 print('files',len(rows),'logical GB',sum(v[1] for f,g,v,b,h in rows)/1e9,'physical GB',sum(v[1]/1e9 for v in set(counts) if counts[v]==Path(next(f for f,g,a,b,h in rows if tuple(a)==v)).stat().st_nlink))
 print(collections.Counter(Path(f).relative_to(base).parts[1] for f,g,v,b,h in rows))
elif sys.argv[1:] == ['verified-cleanup']:
 rows=json.loads(plan.read_text())
 targets=set(Path(x[0]) for x in rows)
 assert len(rows)==len(targets)==1880
 for f,g,a,b,h in rows:
  p=Path(f);ref=Path(g)
  assert candidate(p) and ref not in targets and p.name==ref.name
  assert tuple(a)==checked(p) and tuple(b)==checked(ref) and a[1]==b[1]
 start=shutil.disk_usage(base).free
 with plan.with_name('removed.jsonl').open('x') as out:
  for f,g,a,b,h in rows:
   p=Path(f);ref=Path(g)
   if tuple(a)!=checked(p) or tuple(b)!=checked(ref):raise ValueError(f)
   p.unlink()
   out.write(json.dumps([f,g,h])+'\n')
 for f,g,a,b,h in rows:assert checked(Path(g))==tuple(b)
 print("Removed",len(rows),"free bytes",start,shutil.disk_usage(base).free)
