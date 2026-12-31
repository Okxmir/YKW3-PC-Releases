"""Compare presentation intervals in captured runs, including scene transitions."""
import csv, statistics as stats, sys
from pathlib import Path

root=Path(__file__).parent
for name in sys.argv[1:]:
    path=root/name
    with (path/'ecran.tsv').open() as f:
        rows=list(csv.DictReader(f, delimiter='\t'))
    assert all(r['succes']=='1' for r in rows),name
    assert 'exploration' in [r['ecran'] for r in rows]
    ms=[int(r['presente_ns'])*1e-6 for r in rows]
    delta=[b-a for a,b in zip(ms,ms[1:])]
    first=next(i for i,row in enumerate(rows) if row['ecran']=='exploration')
    print(name, 'arrival',round(max(delta[first-35:first+8]),1))
    for label,values in [('all',delta),('in-game',delta[first-35:])]:
        print(' ',label,'frames',len(values),'fps',round(1000/stats.mean(values),2),
              'p99',round(stats.quantiles(values,n=100)[98],2),'worst',round(max(values),1),
              '>50ms',sum(d>50 for d in values),'>100ms',sum(d>100 for d in values))
