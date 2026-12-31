import csv, sys, re, statistics
from pathlib import Path
root = Path(__file__).parent
def metrics(case):
    p=root/case
    log=(p/'jeu.log').read_text(errors='replace')
    print(case, len(re.findall('cache: SSD',log)), 'SSD files')
    print('loaded',re.findall('remaster: texturesHD=.*',log)[-1])
    trace=(p/'profile/loading.tsv').read_text().splitlines()
    images=[r.split('\t') for r in trace if r.startswith('image')]
    print('texture calls, distinct, MiB:', len(images),len(set(map(tuple,images))),sum(int(r[3])*int(r[4])*4 for r in images)//1048576)
    screens=list(csv.DictReader((p/'ecran.tsv').open(),delimiter='\t'))
    times=[int(r['consomme_ns'])/1e6 for r in screens]
    deltas=[b-a for a,b in zip(times,times[1:])]
    print('ms between frames p50 p99 worst, count >50ms:',*(round(v,1) for v in (statistics.median(deltas),statistics.quantiles(deltas,n=100)[98],max(deltas))),sum(v>50 for v in deltas))
    for i,r in enumerate(screens):
        if i and screens[i-1]['ecran']!=r['ecran'] and r['ecran'] not in ['jeu','sous-titres']:
            print(r['ecran'],round(times[i]),'worst nearby',round(max(deltas[max(0,i-35):i+8]),2))
    return set(map(tuple, images))

first,second=sys.argv[1:]
a=metrics(first)
b=metrics(second)
print('distinct textures missing/added:',len(a-b),len(b-a))
for shot in ['world','menu','bag','bag2']:
    def layouts(case):
        p=root/case
        layers=[r.split('\t') for r in (p/(shot+'.tsv')).read_text().splitlines()[1:]]
        return (p/(shot+'.zones')).read_text(),[r[:1]+r[2:7] for r in layers]
    x,y=layouts(first), layouts(second)
    print(shot,'controls and layer signatures match:',x[0]==y[0],x[1]==y[1])
