from pathlib import Path
import csv, subprocess, os
env=dict(os.environ,PAD_REGRESSION="1")
files=[p for d in ['Release123','PadEightV2','essais/ami15'] for p in (Path('..')/d).glob('**/*.tsv' if 'essais' in d else '*/*.tsv') if p.read_bytes()[:17]==b'screen\tframe\thash']
assert len(files)>50
for i in range(0,len(files),60):
 batch=files[i:i+60]
 a,b=[subprocess.check_output([str(Path(exe).resolve()),*batch],env=env) for exe in ['Baseline.exe','Replay.exe']]
 assert a==b and len(a.splitlines())==len(batch)
print('Unchanged menu layouts + click targets:',len(files))
with open('roles.txt','w') as out:
 for lg in ('en','fr','de','it','es'):
  idx=Path('../SingleROM/Proof')/lg/'Index' if lg!='fr' else Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr/Index')
  with (idx/'textures.tsv').open(encoding='utf8') as f:
   assets={a['name']:(k,a['fmt']) for a,k in zip(csv.DictReader(f,delimiter='\t'),(idx/'keys.txt').read_text().splitlines(),strict=True) if '/rafting' in a['name'] or '/pause_' in a['name']}
  pause=assets['data/menu/pause_u_'+lg+'.xa/000.xi'][0]
  for n,(k,fmt) in assets.items():
   if 'rafting' not in n or k=='538db318aa54c315':continue
   role=4 if 'telop' in n else 2 if 'rafting_game' in n else 1
   print(lg,pause,k,fmt,role,n,file=out)

