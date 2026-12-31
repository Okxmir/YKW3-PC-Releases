from pathlib import Path
import sys
a={k:v.split('/')[2].split('.xa')[0].replace('_en','') for k,v in (line.strip().split(' ',1) for line in Path('work/BlastersUI/assets.txt').read_text().splitlines()) if v.count('/')>=2}
for nm in sys.argv[2:]:
 p=Path('work/essais')/sys.argv[1]/(nm+'.tsv')
 if not p.exists():continue
 layers=[r.split() for r in p.read_text().splitlines()[1:] if r.endswith('0')]
 print(nm,end=' ')
 for scr in '01':
  print(' '.join(dict.fromkeys((a.get(r[2],r[2][:5])) for r in layers if r[0]==scr)),end=' | ')
 print()
