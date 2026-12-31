"""Local verification of drag, click and circles in a test fight. It is limited to the control files of an ongoing trial profile, without access to Windows keys."""
import csv, sys, time, math, argparse, re
from pathlib import Path
from test_folders import emplacement
from collections import deque

def path(cells):
    # A fork can require passing an already charged cell again. Search
    # only along lit neighbours, starting and ending at a tip.
    if not cells:return ()
    grid=sorted(cells)
    for diag in (False,True):
        queue=deque([(i,1<<i,(i,)) for i in grid])
        done=set()
        while queue:
            i,seen,trail=queue.popleft()
            if seen.bit_count()==len(cells):return trail
            if (i,seen) in done:continue
            done.add((i,seen))
            for j in grid:
                a,b=abs(i//3-j//3),abs(i%3-j%3)
                if (max(a,b) if diag else a+b)==1:
                    queue.append((j,seen | 1<<j,trail+(j,)))
    return ()

def point(i):
    return [51,85,119][i%3],[75,109,144][i//3]
def click(x,y,d=3):return f'click {x} {y} {d}'
def line(trail):
    pts=[]
    for a,b in zip(trail,trail[1:]):
        x,y=point(a);u,v=point(b)
        pts.append(f'drag {x} {y} {u} {v} 5')
    if len(trail)==1:pts.append(click(*point(trail[0]),4))
    return pts+['wait 5']
def spin():
    return [click(round(85+38*math.cos(j*math.pi/7)),round(109+38*math.sin(j*math.pi/7)),2) for j in range(98)]
def command(layers):
    if any(n==360 and x1-x0>198 for n,x0,y0,x1,y1,a in layers):return 'cercle',spin()
    # Slots use three animated 56px columns. Each click actually stops a
    # reel. Timing is deliberately independent of the rewards.
    if sum(n==6 and 25<x1-x0<66 and 26<y1-y0<66 for n,x0,y0,x1,y1,a in layers)>=7:
        return 'rouleau',[click(94,187,6),'wait 27']
    points={}
    for n,x0,y0,x1,y1,a in layers:
        x=(x0+x1)/2;y=(y0+y1)/2
        if n not in (30,48) or not 20<x1-x0<100:continue
        i,j=round((x-104)/56),round((y-48)/56)
        if not (0<=i<=2 and 0<=j<=2):continue
        if abs(x-104-56*i)>4 or abs(y-48-56*j)>4:continue
        points[3*j+i]=(n,a)
    if len(points)>=7:
        cells={i for i,(n,_) in points.items() if n==30}
        trail=path(cells)
        if trail:return 'relier'+''.join(str(v) for v in trail),line(trail)
        return 'observation',['wait 13']
    if points:
        result=[]
        for i in sorted(points,key=lambda k:-points[k][1]):
            result.extend([click(*point(i),4),'wait 4'])
        return 'pression'+''.join(map(str,points)),result+['wait 5']
    return 'observation',['wait 14']

def exercice(d,prefix,first):
    def send(seq):
        with (d/'cmd').open('a',encoding='ascii',newline='\n') as f:f.write('\n'.join(seq)+'\n')
    def snap(n):
        base=d/(prefix+str(n))
        if base.with_suffix('.zones').exists():raise FileExistsError(base)
        send(['shot '+base.stem])
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            file=base.with_suffix('.zones')
            if file.is_file() and file.stat().st_size>1:break
            time.sleep(.017)
        else: raise TimeoutError(base)
        mode=file.read_text('utf8').splitlines()[0]
        if mode!='charge':return mode,[]
        with base.with_suffix('.tsv').open(encoding='ascii') as f:
            layers=[(int(r['vertices']),*(float(r[k]) for k in ('x0','y0','x1','y1','alpha')))
                    for r in csv.DictReader(f,delimiter='\t') if r['screen']=='1' and r['hash']=='6a80dbfb88a3ff76']
        return mode,layers
    if first: send(first.strip(';').split(';'))
    for i in range(18):
        mode,items=snap(i)
        if mode!='charge':
            print('End of gestures',mode,flush=True)
            break
        label,seq=command(items)
        print(prefix,i,label,flush=True)
        send(seq)
    send(['wait 57','shot '+prefix+'sort','wait 151','shot '+prefix+'impact','wait 173','shot '+prefix+'points',
          'wait 171','shot '+prefix+'bilan','wait 186','shot '+prefix+'resultat'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('essai')
    p.add_argument('prefixe')
    p.add_argument('--avant',default='')
    p.add_argument('--attendre',type=float,default=0,help='Attendre la fin du scénario avant le geste, en secondes')
    opt=p.parse_args()
    if not all(re.fullmatch('[a-zA-Z0-9_-]{1,30}',v) for v in (opt.essai,opt.prefixe)):raise ValueError('Noms courts requis')
    d=emplacement(opt.essai)
    if opt.attendre>0:
        deadline=time.monotonic()+min(opt.attendre,3600)
        while time.monotonic()<deadline:
            if (d/'mesures.json').exists():raise RuntimeError('Already finished')
            try: s=(d/'status').read_text('ascii')
            except OSError:s=''
            m=re.match(r'done (\d+) of (\d+) frame (\d+)',s)
            if m and int(m[1])>=int(m[2])>0:
                print(s.strip(),flush=True)
                break
            time.sleep(.04)
        else: raise TimeoutError(d)
    if not (d/'profil').is_dir() or not (d/'status').is_file() or (d/'mesures.json').exists():raise ValueError('Inactive profile')
    exercice(d,opt.prefixe,opt.avant)
