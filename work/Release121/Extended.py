from pathlib import Path
import os,subprocess,collections
os.environ['PATH']=str(Path('Kit').resolve())+os.pathsep+os.environ['PATH']
os.environ['PAD_REGRESSION']='1'
files=[]
for dir in "Controls106 BlastersOnline/QA BattlePad essais/btFinal essais/dlKitFr essais/dlTestGermany essais/dlTestSpain essais/dlTestItaly essais/bagdeVerified essais/bagitVerified essais/bagesVerified essais/bagEn3 essais/PadNav105FinalEN4 essais/PadNav105FinalFR4 Combat109 Companion109 ZombieUI BingoUI BlastersStage/Final BlastersStage/Multi BlastersStage/Boss BlastersStage/Coop Release116/FinalRide Release116/City Release116/Esp essais/combat118 essais/equipe118 essais/TrailerBattle essais/hudKitFr essais/titre105 essais/PadNav105Field essais/BingoFinalFR essais/bagfrKitFull essais/train essais/menuKitFr".split():
 for f in (Path('..')/dir).rglob('*.tsv'):
  if f.stem.startswith(('adapt-','ecran')) or not f.with_suffix('.zones').exists() or f.stat().st_size>500000:continue
  if not f.open('rb').read(36).startswith(b'screen\tframe\thash'):continue
  files.append(f)
print(len(files),'cases',flush=True)
def run(exe):
 lines=[]
 for i in range(0,len(files),50):
  a=subprocess.run([str(Path(exe+'.exe').resolve()),*map(str,files[i:i+50])],stdout=subprocess.PIPE,check=True)
  lines+=a.stdout.splitlines()
 assert len(lines)==len(files)
 return lines
old=run('Original')
new=run('Replay')
print(collections.Counter(line[len(str(f))+1:].split()[0].decode() for f,line in zip(files,old)))
changes=[(a,b) for a,b in zip(old,new) if a!=b]
Path("Diff.log").write_bytes(b"\n".join(a+b" => "+b for a,b in changes))
print(len(changes),'changes')
for a,b in changes[:20]:print(a[:95],b[:95])

