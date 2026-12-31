"""Trace validation of the actual graphics layers present, with their touch coordinates."""
from textures import candidates,ANALYSIS,WORK,ROOT
from pathlib import Path
from test_folders import emplacement
import csv,sys,argparse

def mapping():
    return {r['gpu']:r['name'] for r in candidates().values()}

def build():
    dest=ANALYSIS/'calques.tsv'
    with dest.open('w',encoding='utf8') as f:
        for code,name in sorted(mapping().items()):f.write(f'{code}\t{name}\n')

def load():
    src=ANALYSIS/'calques.tsv'
    if not src.exists():build()
    return dict(l.split('\t',1) for l in src.read_text(encoding='utf8').splitlines())

def short(path):
    return path.removeprefix('data/menu/').replace('.xa/','#').replace('.xi','').replace('fnt/ft_','FONT_')

def report(trial,shots,screen,full,coords,idcode):
    base=emplacement(trial)
    names=load()
    for shot in shots:
        p=base/(shot+'.tsv')
        if not p.exists():print(shot,'?');continue
        print(shot)
        with p.open() as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        for s in '01':
            if s not in screen:continue
            mem=set();chunks=[]
            for row in rows:
                if row['screen']!=s or (not full and row['depth']=='1'):continue
                code=row['hash']
                k=short(names.get(code,'MOV' if row['w']=='512' and row['fmt']=='1' else code))
                if not coords and k in mem:continue
                mem.add(k)
                if coords:
                    xy=','.join(str(round(float(row[c]))) for c in ('x0','y0','x1','y1'))
                    k+=f' {xy} v{row["vertices"]} a{row["alpha"]}'
                chunks.append((code+' ' if idcode else '')+k)
            print(('HAUT' if s=='0' else 'BAS'),('\n' if coords else ' | ').join(chunks))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('trial')
    p.add_argument('shots',nargs='*')
    p.add_argument('--screen',default='01')
    for s in ['coords','full','idcode']:p.add_argument('--'+s,action='store_true')
    a=p.parse_args()
    if a.trial=='index':build()
    else:report(**vars(a))
