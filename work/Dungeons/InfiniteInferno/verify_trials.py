"""Read the actual private test captures, never a manufactured game state.

The floor identifiers are the minimap draw calls in the eight reference
visits. This only checks the observed transitions and already-played fights.
It deliberately cannot certify the difficulty of another battle engine.
"""
from pathlib import Path
import argparse, json, re

ROOT = Path(__file__).resolve().parent / 'Trials'
MAPS = ('fd110a84d8f7b89b','4eb751fd1d1a7ac0','17bf84b6313b249f','d1ae0042adcfa136',
        '15ad7a85d427d0d4','e8aeb3c62df22bb3','cde52cd03e056e73','0d8eb1eefda1b6d2')
HD = dict(fr='DeltaFR2',en='DeltaEN3',de='DeltaDE2',it='DeltaIT2',es='DeltaES1')
DUELS = ('GateReal1','Guard02Parts2','Guard03Parts2','Guard04Final1',
         'Guard05Parts2','Guard6FR2','Guard7IT2','Guard8FR4')
def check(ok, message):
    if not ok:
        raise ValueError(message)
def frame(name, shot, state=None):
    fn = ROOT / name / (shot+'.png')
    with fn.open('rb') as f:
        check(f.read(8) == b'\x89PNG\r\n\x1a\n' and fn.stat().st_size>10000,fn)
    kind = fn.with_suffix('.zones').read_text('utf8').splitlines()[0]
    if state:
        check(kind == state, (fn,kind,state))
    return fn
def floor(name, shot):
    fn=frame(name,shot,'exploration')
    with fn.with_suffix('.tsv').open(encoding='utf8') as f:
        row=next(r.split('\t') for r in f if r.startswith('1\t'))
    check(row[2] in MAPS and row[3]=='1024',(fn,row[:6]))
    return MAPS.index(row[2])+1
def log(name):
    return (ROOT/name/'jeu.log').read_text(encoding='utf8', errors='replace')
def on_entry(name):
    check(floor(name,'inside')==floor(name,'hall')==1,name)
    check(frame(name,'inside').read_bytes()!=frame(name,'hall').read_bytes(),name)
def check_installs():
    results={}
    for lang,name in HD.items():
        on_entry(name)
        trace=log(name)
        matches=re.findall(r'remaster: texturesHD=(\d+).*erreurs=(\d+)',trace)
        check(matches and int(matches[-1][0])>0 and matches[-1][1]=='0',(lang,matches))
        check('controle: delai depasse' not in trace,name)
        results[lang]={'visit':name,'textures_loaded':int(matches[-1][0]),'errors':0}
    for name in ('OriginalPlay01','HDPlay01'):
        on_entry(name)
    return results
def check_individual():
    for i,name in enumerate(DUELS,1):
        check(floor(name,'inside' if i==1 else 'entry')==i,name)
        frame(name,{1:'result_1c',8:'victory'}.get(i,'endState'),'victoire')
        frame(name,'reward1' if i==1 else 'reward','recompenses')
    check(floor('Guard8FR4','top')==1,'return after boss')
    check(floor('Reload8FR1','inside')==1 and floor('Reload8FR1','down')==8,'saved rope')
    return list(DUELS)
def check_run(name, count):
    cmds=(ROOT/name/'cmd').read_text('ascii').splitlines()
    shots=[q[5:] for q in cmds if q.startswith('shot ')]
    check(shots.count('journal')==1 and len(shots)==len(set(shots)), 'ambiguous test captures')
    check(floor(name,'inside')==1,'cabin entry')
    at=shots.index('inside')
    results=[]
    for i in range(1,count+1):
        won='result'+str(i)
        reward='reward'+str(i)
        frame(name,won,'victoire')
        frame(name,reward,'recompenses')
        check(at<shots.index(won)<shots.index(reward),won)
        seen=False
        for shot in shots[at:shots.index(won)]:
            if frame(name,shot).with_suffix('.zones').read_text('utf8').splitlines()[0]!='exploration':
                continue
            try:
                if floor(name,shot)==i:
                    seen=True
                    break
            except (ValueError, StopIteration):
                continue
        check(seen,'missing visit to floor '+str(i))
        results.append({'circle':i,'entry':shot,'victory':won,'reward':reward})
        at=shots.index(reward)
    return results
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',default='EightTrail02')
    parser.add_argument('--count',type=int,choices=range(1,9),default=8)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    evidence=dict(installs=check_installs(),individual=check_individual(),
                  route=args.run,continuous=check_run(args.run,args.count))
    if args.output:
        with args.output.open('x',encoding='utf8') as f:
            json.dump(evidence,f,indent=2)
    print(len(evidence['installs']),'HD editions,',len(evidence['individual']),
          'isolated victories,',len(evidence['continuous']),'consecutive victories verified')
