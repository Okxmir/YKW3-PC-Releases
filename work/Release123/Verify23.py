import itertools,collections,hashlib
from pathlib import Path
import sys
exe=Path('Kit/Engine.exe').read_bytes()
for test,ref in [('RedVerified','Red21'),('PadVerified','VerifiedPad'),('KaiVerified',None)]:
 p=Path(test)
 assert exe==(p/'PadTest.exe').read_bytes()
 if ref:
  orig=Path('../Release121')/ref
  files=[f for f in orig.glob('*.zones') if not f.stem.startswith(('adapt-','mirror','back_','pad'))]
  diff=[]; missing=[]
  for f in files:
   dest=p/f.name
   if not dest.exists():missing.append(f.stem)
   elif dest.read_bytes()!=f.read_bytes():diff.append(f.stem)
  assert not diff and not missing,(diff,missing)
  print(test,len(files),'changed:',diff,'missing:',missing)
 rows=lambda name:[a.split('\t')[2] for a in (p/name).read_text().splitlines() if a.count('\t')>=3]
 visible=rows('ecran.tsv')
 modes=[k for k,g in itertools.groupby(visible)]
 print(test, 'overlays:',visible.count('adaptation'),'presented during transitions:',visible.count('pad_motion'),'Kai entrances:',modes.count('kainet'),'last:',modes[-3:])
 assert 'adaptation' not in visible and 'transition_pad' not in visible
 if test=='KaiVerified':assert modes.count('kainet')==5
 assert 'fatal:' not in (p/'jeu.log').read_text(errors='replace')
 for i,m in enumerate(modes):
  if m=='kainet':
   assert modes[i-1]==modes[i+1]=='pad_motion'
   assert modes[i-2]==modes[i+2]=='applications_equipe'
 assert visible.count('pad_motion')>0
 assert not any(line.split('\t')[3]!='1' for line in (p/'ecran.tsv').read_text().splitlines()[1:])
 assert 'transition_pad' not in rows('plans.tsv')
