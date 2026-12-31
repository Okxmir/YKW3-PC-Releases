from pathlib import Path
import sys,re
p=Path("work/essais")/sys.argv[1]
def data(f):
 rows=(x.split('\t') for x in f.read_text().splitlines() if x.startswith('1\t'))
 return [(x[2][:6],int(x[6]),*map(lambda n:round(float(n)),x[7:11])) for x in rows]
allfiles=[p/'initial.tsv']+sorted(p.glob('n[0-9]*.tsv'),key=lambda a:int(re.search(r'\d+',a.stem)[0]))
if not allfiles[0].exists():exit()
base=data(allfiles[0])
print('baseline',base[:21])
for f in allfiles:
 print(f.stem,f.with_suffix('.zones').read_text().splitlines()[0],[v for v in data(f) if v not in base and v[0] not in ('4e9327','ba898d')][:5])
