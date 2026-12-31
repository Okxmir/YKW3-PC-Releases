from pathlib import Path
import numpy as np
import sys
import re
for name in sys.argv[1:]:
 d=Path(name)
 log=(d/'jeu.log').read_text(encoding="utf-8",errors="ignore")
 s=[r.split() for r in (d/'ecran.tsv').read_text().splitlines() if len(r.split())==5 and r[0].isdigit()]
 t=np.array([int(r[1]) for r in s if r[2]=='exploration'])*1e-6
 # Drop loading, menu transitions and captures from each exploration interval.
 groups=np.split(t,np.flatnonzero(np.diff(t)>1000)+1)
 def metrics(g):
  h=np.diff(g[(g>g[0]+3000)&(g<g[-1]-200)])
  return (len(h),h)
 intervals=[metrics(g)[1] for g in groups if g[-1]-g[0]>3800]
 all_t=np.concatenate(intervals)
 print(name,'windows',[len(a) for a in intervals],'FPS, p95 ms, p99 ms, >25 ms',round(1000/np.mean(all_t),2),*np.round(np.percentile(all_t,[95,99]),2),sum(all_t>25),'dropped',sum(r[3]!='1' for r in s))
 assert 'fatal' not in log and 'banque: fin' in log and 'erreurs=0' in log

