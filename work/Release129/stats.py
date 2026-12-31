from pathlib import Path
import statistics, sys
for case in sys.argv[1:]:
    root=Path(case)
    presents=[tuple(map(int,l.split())) for l in (root/'profile/presents.tsv').read_text().splitlines() if len(l.split())==3]
    swaps=[l.split() for l in (root/'ecran.tsv').read_text().splitlines() if len(l.split())==5 and l[0].isdigit()]
    print(case,len(presents),'failed',sum(1 for r in presents if not r[2]))
    start=max(presents[0][0],presents[-1][0]-6_000_000_000)
    def report(label,a):
        if len(a)<2: return
        d=sorted([(j-i)/1e6 for i,j in zip(a,a[1:])])
        p=[round(d[int((len(d)-1)*i/100)],2) for i in [0,5,50,95,99,100]]
        print(label, round((a[-1]-a[0])/1e9,2),'s',round(1000/statistics.mean(d),2),'Hz',p,'ms')
    report('all', [r[0] for r in presents])
    report('end', [r[0] for r in presents if r[0]>=start])
    report('swaps', [int(r[1]) for r in swaps if start<=int(r[1])<=presents[-1][0]])
    print('end scene',swaps[-1][2] if swaps else '?')
