from pathlib import Path
import sys,numpy as np
from PIL import Image
for case in sys.argv[1:]:
 p=Path(case)
 s=[r.split() for r in (p/'ecran.tsv').read_text().splitlines() if len(r.split())==5 and r[0].isdigit()]
 print(case,'swaps',len(s),'failed',sum(r[3]!='1' for r in s))
 t=np.array([int(r[1]) for r in s if r[2]=='exploration'])*1e-6
 t=t[t>t[-1]-6000]
 d=np.diff(t)
 print('last 6s displayed',round(1000/np.mean(d),2),'p50,95,99',np.round(np.percentile(d,[50,95,99]),2),'stalls >25ms',sum(d>25))
 if (p/'batches.tsv').exists():
  data=np.loadtxt(p/'batches.tsv',dtype=np.int64,ndmin=2)
  import collections
  for k,n in collections.Counter(tuple(map(int,r[1:5])) for r in data).most_common(3):
   a=data[(data[:,1:5]==k).all(axis=1),5]*1e-6
   print(k,n,np.round(np.percentile(a,[10,50,90,95]),3))
 if not case.startswith('Test'):continue
 for image in ['scene','menu','bottom','world']:
  def im(name):return np.array(Image.open(Path(name)/(image+'.png')).convert('RGB')).astype(np.int16)
  a,b=im(case.replace('Test','Base')),im(case)
  v=np.abs(a-b)
  print(image,'unchanged %',round(100*np.mean(np.all(a==b,axis=2)),3),'mean error',round(v.mean(),3),'nontrivial %',round(100*np.mean(v.max(axis=2)>8),3))
