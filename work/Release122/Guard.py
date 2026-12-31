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
def check(files):
 out=[]
 for i in range(0,len(files),60):
  a=subprocess.run([str(Path('Guard.exe').resolve()),*map(str,files[i:i+60])],capture_output=True,check=True)
  out+=a.stdout.decode().splitlines()
 assert len(out)==len(files)
 return [f for f,r in zip(files,out) if r=='1']
for group in [files,list(Path('Red22').glob('adapt-*.tsv')),list(Path('PadFinal').glob('adapt-*.tsv')),list(Path('../Release121/VerifiedPad').glob('adapt-*.tsv')),list(Path('../Release121/Red21').glob('adapt-*.tsv'))]:
 hits=check(group)
 print(len(hits),'of',len(group),'suppressed', [str(p) for p in (hits if group==files else set(group)-set(hits))][:10])
