from pathlib import Path
import zipfile,hashlib,struct,sys
test=Path("work/essais")
def mode(run,k):
 p=test/run/k
 assert struct.unpack('>II',p.with_suffix('.png').read_bytes()[16:24])==(1920,1080)
 return p.with_suffix('.zones').read_text().splitlines()[0]
def check(run,expect):
 for k,m in expect.items():
  observed=mode(run,k)
  assert observed==m,(run,k,m,observed)
 log=(test/run/'jeu.log').read_text('utf8',errors='replace')
 assert 'fatal:' not in log and 'packs: edition=' in log
 print(run,len(expect),'OK')
def verify(run,prefix):
 check(run,{prefix+k:'blasters_'+m for k,m in dict(stable="raid",first="raid",second="raid",third="raid",bag="sac",pause="pause",settings="reglages",resume="raid",retire="confirmation").items()})
 last=None
 for i,k in enumerate(['stable','first','second','third']):
  src=test/run/(prefix+k)
  layers=[a.split() for a in src.with_suffix(".tsv").read_text().splitlines()[1:]]
  faces=[r[2] for r in layers if r[0]=='1' and r[3:6]==['64','64','4'] and r[8]=='207.00' and r[7] in ('120.00','168.00','216.00')]
  assert len(faces)==3
  if last:assert [j for j in range(3) if last[j]!=faces[j]]==[i-1]
  last=faces
  boxes=[]
  for line in src.with_suffix(".zones").read_text().splitlines()[1:]:
   x,y,w,h=map(float,line.split()[5:9])
   assert 0<=x<x+w<=428 and 0<=y<y+h<=240
   assert not any(a<x+w and x<a+c and b<y+h and y<b+d for a,b,c,d in boxes)
   boxes.append((x,y,w,h))
  assert len(boxes)==7
verify('btFinal','')
verify('btKitFr2','real')
check('btFinal',{'start':'blasters_camp','go':'blasters_donjons','talk':'blasters_depart','teamView':'blasters_equipe','already':'blasters_message','changed':'blasters_equipe','replace':'blasters_confirmation','save':'blasters_sauvegarde','fail':'blasters_fin'})
check('btKitFr2',{'start':'blasters_camp','list':'blasters_donjons','departure':'blasters_depart','continue':'blasters_raid'})
for n in ['dlKitFr','dlTestItaly','dlTestGermany','dlTestSpain','dlC']:
 p='fr' if n=='dlC' else ''
 check(n,{p+k:m for k,m in dict(wheel='d_link',use='loupe',drill='d_link_foreuse',cleanActual='d_link_aspirateur',courses='d_link_aspirateur').items()})
z=Path("D:/YoKaiWatch3-1080p/YKW3-PC-Builder-Blasters.zip")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(z.read_bytes())==Path(str(z)+'.sha256').read_text().split()[0]
with zipfile.ZipFile(z) as pack:
 assert pack.testzip() is None
 for line in pack.read('SHA256SUMS.txt').decode().splitlines():
  digest,name=line.split('  ',1)
  assert sha(pack.read(name))==digest==sha((Path('work/SingleROM/Kit')/name).read_bytes())
 print(len(pack.namelist()),'ZIP entries verified')
check('btFinal',{'box5':'blasters_coffre','stock5':'blasters_stock'})
