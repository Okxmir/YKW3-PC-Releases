"""Checks the HD player on each decoded film from the cartridge. Control out of progress."""
import argparse, csv, io, json, os, re, struct, subprocess, time
from pathlib import Path
from test_folders import emplacement
from movies import ANALYSIS, EXTRACT, frames
from codec import WORK,ROOT,BUILD
from deliver import ecrire

HEADER=struct.Struct('<IIIIQ')

def keys(name,h):
    result=[]
    with (ANALYSIS/(name+'.frames')).open() as f:
        for line in f:
            k=tuple(int(n,16) for n in line.split())
            if len(k)!=(3 if h==240 else 9): raise ValueError('Video plans')
            result.append((k,) if h==240 else (k[3:6],k[6:9]))
    return result

def calib(folder,send):
    if not folder:return 0
    base=emplacement(folder)/'profil'
    table=(base/'frames.log').read_text('ascii').splitlines()
    n=0
    for p in sorted(base.glob('y2r-*.bin')):
        i=int(p.stem.split('-')[1])
        fields=table[i-1].split()
        if int(fields[0])!=i or fields[1]!='400x240' or p.stat().st_size!=144000:raise ValueError(p)
        send(HEADER.pack(0,i,240,1,int(fields[-1],16)))
        send(p.read_bytes())
        n+=1
    if not n:raise ValueError('Il faut des relevés y2r et un fichier frames.log')
    return n

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('nom')
    parser.add_argument('--integral',action='store_true')
    parser.add_argument('--pack',type=Path,default=ROOT/'YoKaiWatch3/HD')
    parser.add_argument('--calibrer',help="Nom d'un essai du jeu avec le générique enregistré")
    parser.add_argument('--captures',type=int,default=3,choices=range(1,11))
    args=parser.parse_args()
    base=emplacement(args.nom,True)
    env={**os.environ,'YKW3_TEST_DATA':str(base),'YKW3_TEST_PACK':str(args.pack.resolve())}
    base.mkdir(parents=True)
    data=json.loads((ANALYSIS/'mobiclip.json').read_text())
    ordered=list(data)
    index={name:keys(name,i['height']) for name,i in data.items()}
    plan=[];rows=[]
    t0=time.monotonic()
    with (base/'controle.log').open('wb') as log:
        proc=subprocess.Popen([BUILD/'controlemov.exe'],cwd=BUILD,stdin=subprocess.PIPE,stdout=log,stderr=log,
                              env=env,bufsize=2**20,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with proc.stdin:
                send=proc.stdin.write
                control=calib(args.calibrer,send)
                for pos,(name,info) in enumerate(data.items()):
                    n=info['frames']
                    shots={int(n*(j+.5)/args.captures) for j in range(args.captures)}
                    samples=shots|{0,1,2,3,n-1,n-2,n-3,n-4}|{int(n*j/25) for j in range(1,25)}
                    print(name,info['width'],info['height'],n,flush=True)
                    for i,pixels in enumerate(frames(EXTRACT/'mov'/(name+'.moflex'),info)):
                        if not args.integral and i not in samples:continue
                        flags=(2 if i in shots else 0)|(4 if i%2 else 0)|(8 if i%3 else 0)
                        send(HEADER.pack(pos,i,info['height'],flags,0));send(pixels)
                        row=index[name][i]
                        plan.append((pos,i,len(row)))
                        rows.extend(dict.fromkeys(row))
        finally:
            if not proc.stdin.closed:proc.stdin.close()
            code=proc.wait(timeout=45)
            if code:raise RuntimeError((base/'controle.log').read_text('utf8',errors='replace')[-600:])
    trace=(base/'controle.log').read_text('utf8',errors='replace')
    mainstats=re.search(r'RGB=(\d+) mode=(\d+) images=(\d+)',trace)
    if not mainstats or int(mainstats[1])!=control or int(mainstats[3])!=len(plan):raise ValueError('Interrupted decoding')
    with (base/'verification.tsv').open('r') as f:
        test=[(int(r['film']),int(r['image']),int(r['plans'])) for r in csv.DictReader(f,delimiter='\t')]
    if plan!=test:raise ValueError('Chronology of incorrect surfaces')
    loaded=[]
    with (base/'chargement.tsv').open('r') as f:
        for typ,path,ID,part in csv.reader(f,delimiter='\t'):
            if typ!='film':raise ValueError(typ)
            loaded.append(index[Path(path).stem][int(ID)][int(part)])
    differences=sum(a!=b for a,b in zip(rows,loaded))+abs(len(rows)-len(loaded))
    seen=[tuple(map(int,line.split())) for line in (base/'cinema.tsv').read_text().splitlines()]
    sse=int(re.search(r'SSE41=(\d+)',trace)[1])
    scalar,vector=map(int,re.search(r'scalar=(\d+) simd=(\d+)',trace).groups())
    if sse not in (0,67108864) or bool(vector)!=bool(sse):raise ValueError('Control SSE4.1')
    retained=int(re.search(r'retained=(\d+)',trace)[1])
    if retained!=len(plan)//31:raise ValueError('Surface conservation')
    packed=int(re.search(r'media=(\d+)',trace)[1])
    if packed not in (0,25165824):raise ValueError('SIMD operations')
    result=dict(operations_ARMv6=packed,plans_gardes_et_reverifies=retained,tests_SSE41=sse,ns_scalaire=scalar,ns_SIMD=vector,acceleration_conversion=round(scalar/vector,2) if vector else None,
                type='flux décodés hors progression et lecteur HD natif',integral=args.integral,
                films={name:sum(1 for j,i,h in test if j==n) for n,name in enumerate(ordered)},images=len(test),
                surfaces=sum(k for _,_,k in test),reconnues=sum(x[2] for x in seen),
                voisins=sum(x[3]==1 for x in seen),calibrees=sum(x[3]==2 for x in seen),lectures_previsibles=len(rows),lectures=len(loaded),
                differences=differences,conversion_RGB=control,coefficient_RGB=int(mainstats[2]),
                captures=len(list(base.glob('film-*.png'))),secondes=round(time.monotonic()-t0,1))
    ecrire(base/'controle.json',json.dumps(result,ensure_ascii=False,indent=2))
    print(result,flush=True)
    if differences or result['voisins'] or result['calibrees'] or result['reconnues']!=result['surfaces'] or len(seen)!=result['surfaces'] or result['captures']!=len(data)*args.captures:
        raise ValueError('Difference with reference images')
    if args.integral:ecrire(ROOT/'rapports/lecteur-films.json',json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
