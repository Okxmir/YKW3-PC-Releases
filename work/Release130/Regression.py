from pathlib import Path
import csv, subprocess, os
env=dict(os.environ,PAD_REGRESSION="1")
files=[p for d in ['Release123','PadEightV2','essais/ami15','Release126','Release129'] for p in (Path('..')/d).glob('**/*.tsv' if 'essais' in d else '*/*.tsv') if p.read_bytes()[:17]==b'screen\tframe\thash']
files.extend(p for p in Path("Travel").glob("*.tsv") if p.stem not in ['ecran','alarm','expanded'] and p.read_bytes()[:17]==b'screen\tframe\thash')
assert len(files)>50
def report(exe,batch):
 return subprocess.check_output([str(Path(exe).resolve()),*batch],env=env)
alarms=[p for p in files if b'b33c30dd827afcdf' in p.read_bytes()]
for p in alarms:
 assert 'reveil tactile 0 0 320 240 62 6 304 228 0' in report('Replay.exe',[p]).decode(),p
print('Alarm captures:',alarms)
files=[p for p in files if p not in alarms]
for i in range(0,len(files),60):
 batch=files[i:i+60]
 a,b=[report(exe,batch) for exe in ['../Release126/Replay.exe','Replay.exe']]
 assert a==b and len(a.splitlines())==len(batch)
print('Unchanged menu layouts + click targets:',len(files))
for lg in ('fr','de','it','en','es'):
 idx=Path('../SingleROM/Proof')/lg/'Index' if lg!='fr' else Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr/Index')
 with (idx/'textures.tsv').open(encoding='utf8') as f:
  matches=[k for a,k in zip(csv.DictReader(f,delimiter='\t'),(idx/'keys.txt').read_text().splitlines(),strict=True) if a['name']==f'data/menu/timer_d00_{lg}.xa/000.xi']
 assert len(matches)==1
 scene=Path('Travel/alarm.tsv').read_text()
 assert scene.count('b33c30dd827afcdf')>=4
 case=Path(f'clock-{lg}.tsv')
 case.write_text(scene.replace('b33c30dd827afcdf',matches[0]))
 result=report('Replay.exe',[case]).decode().split()
 print(lg,*result[1:])
 assert result[1:]=='reveil tactile 0 0 320 240 62 6 304 228 0'.split()

