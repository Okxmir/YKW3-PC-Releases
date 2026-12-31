"""Independent read-back of a private install against the two source cartridges."""
import io,zipfile
from audit import *
def sha(path):
 with path.open('rb') as fd:return hashlib.file_digest(fd,'sha256').hexdigest()
def contents(path):
 # The lab reserves room for a larger archive directory so alternate
 # test builds do not need to recopy 2 GB. Compare offsets relative to
 # the body, as well as a digest of every byte beyond the directory.
 with path.open('rb') as src, mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ) as data:
  start=u32(data,20)
  records={name:(p-start,n) for name,p,n in arc_index(data)}
  assert len(records)==u32(data,60)
  return records,hashlib.sha256(memoryview(data)[start:]).hexdigest()
def compare_trial(install,trial,game_id):
 src=trial/'profil'/'mods'/game_id/'romfs'
 for name in ['yw_a.fa','yw_lg_'+LANG+'.fa']:
  a,digest=contents(src/name)
  b,built=contents(install/name)
  assert a==b and digest==built,(trial.name,name)
  print(trial.name,name,len(a),'identical entries and payload',digest[:16])
def read_files(path,changes,expected):
 m,t=openrom(sys.argv[3])
 r=t[path.name]
 before=memoryview(m)[r.offset:r.end]
 old={name:(p,n)for name,p,n in arc_index(before)}
 assert path.stat().st_size==expected['size']
 with path.open('rb') as source, mmap.mmap(source.fileno(),0,access=mmap.ACCESS_READ) as data:
  assert hashlib.sha256(data).hexdigest()==expected['hash']
  directory={name:(p,n)for name,p,n in arc_index(data)}
  assert set(directory)==set(old)|set(changes)
  delta=u32(data,20)-u32(before,20)
  for key,(p,n) in old.items():
   if key not in changes:assert directory[key]==(p+delta,n),key
  actual={k:data[p:p+n] for k,(p,n) in directory.items() if k in changes}
  assert actual==changes
  print(path.name,len(directory),'entries,',len(actual),'changes all verified')
  return actual
def check(root,resources,proof,trial=None):
 info=json.loads((resources/(LANG+'.json')).read_text('utf8'))
 editions=['en','fr','de','it','es']
 ngame='00040000001d6%x00'%(8+editions.index(LANG))
 install=root/'Data'/'mods'/ngame/'romfs'
 assert sorted(k.name for k in install.iterdir())==['yw_a.fa','yw_lg_'+LANG+'.fa']
 e,l=current()
 packed=read_files(install/'yw_a.fa',e,info['shared_patch'])
 text=read_files(install/('yw_lg_'+LANG+'.fa'),l,info['language_patch'])
 actual=verify(packed,text)
 assert all(actual[k]==info[k] for k in actual)
 # Compare against every tracked file in the existing unmodified release.
 contents=proof.read_text('ascii').splitlines()
 assert contents[1]=='YKW3-UPDATE-1 1.0.6'
 diff={}
 for line in contents[5:]:
  group,old,key=line.split(' ',2)
  if sha(root/key)!=old:diff[key]=group
 assert diff=={'Builder.exe':'Launcher','Launcher.exe':'Launcher'},diff
 assert sha(root/'Builder.exe')==sha(root/'Launcher.exe')
 z=io.BytesIO()
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as file:
  for name in sorted(diff):file.writestr(name,(root/name).read_bytes())
 assert z.tell()<32*1024*1024
 stats=(root/'Data/Build.log').read_text('utf8')
 assert 'Infinite Inferno' in stats and 'Ready to play' in stats
 assert all(s not in stats for s in ('Compiling x64','Downloading ','Translating ARM','Linking the game module','Rendering text'))
 print(LANG,len(actual['stages']),'circles',actual['dialogue_rows'],'lines, changed from 1.0.6',list(diff),z.tell(),'bytes in launcher group')
 if trial:
  compare_trial(install,trial,ngame)
if __name__=='__main__':check(*map(Path,sys.argv[4:]))
