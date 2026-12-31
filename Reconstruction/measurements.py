"""Statistics from actual executions. A sample rate = 300 VBlanks."""
import argparse, csv, json, statistics, math, sys, re, wave
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from codec import WORK,ROOT

def stats(values,places=3):
    if len(values)==0: return None
    a=np.asarray(values,dtype=float)
    return dict(n=len(a),minimum=round(float(a.min()),places),p05=round(float(np.percentile(a,5)),places),
                mediane=round(float(np.median(a)),places),p95=round(float(np.percentile(a,95)),places),
                maximum=round(float(a.max()),places))

def sound(path):
    if not path.is_file() or path.stat().st_size<=44: return None
    with wave.open(str(path),'rb') as f:
        rate,channels,bits=f.getframerate(),f.getnchannels(),f.getsampwidth()*8
        if bits!=16: raise ValueError(f'Profondeur inattendue {bits}')
        frames,count,hot,same,active=0,0,0,0,0
        peak=np.zeros(channels,dtype=float)
        energy=np.zeros(channels,dtype=float)
        while raw:=f.readframes(rate):
            a=np.frombuffer(raw,'<i2').reshape(-1,channels).astype(float)
            peak=np.maximum(peak,np.abs(a).max(0))
            hot+=int((np.abs(a)>=32767).sum())
            energy+=np.square(a).sum(0)
            frames+=len(a)
            if channels==2:same+=int((a[:,0]==a[:,1]).sum())
            if np.abs(a).max()>64:active+=1
            count+=1
    if not frames:return {'trames':0}
    rms=20*np.log10(np.maximum(1e-10,np.sqrt(energy/frames)/32768))
    return dict(hz=rate,canaux=channels,bits=bits,secondes=round(frames/rate,3),
                secondes_non_muettes=active,blocs=count,rms_dbfs=rms.round(2).tolist(),
                cretes=peak.tolist(),echantillons_pleine_echelle=hot,
                proportion_G_D_differentes=round(1-same/frames,4) if channels==2 else None)
def swaps(path):
    if not path.is_file():return None
    with path.open(encoding='ascii') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    if len(rows)<2:return None
    keys=[row['ecran'] for row in rows]
    completed=np.array([int(r['presente_ns']) for r in rows],np.int64)
    picked=np.array([int(r['consomme_ns']) for r in rows],np.int64)
    if np.any(completed<picked) or np.any(completed[:-1]>picked[1:]):raise ValueError('Order of comments')
    delta=np.diff(completed)/1e6
    def describe(data):
        if not len(data):return None
        return dict(n=len(data),duree_s=round(data.sum().item()/1e3,3),changements_s=round(float(1000/data.mean()),3),
                    intervalle_ms=stats(data),plus_50ms=int((data>50).sum()),plus_100ms=int((data>100).sum()))
    result=dict(methode='Changements de tampon principal avant et après SDL_RenderPresent dans une fenêtre de contrôle masquée. Les répétitions du même tampon ne comptent pas.',
                echecs=sum(1 for row in rows if row['succes']!='1'),total=describe(delta),rendu_sdl_ms=stats((completed-picked)/1e6))
    # Do not bridge two distinct visits to a mode or hide transitions from total.
    key=np.array(keys)
    result['ecrans']={k:describe(delta[(key[:-1]==k)&(key[1:]==k)]) for k in sorted(set(keys))}
    return result

def trial(name):
    from test_folders import emplacement
    d=emplacement(name)
    data=json.loads((d/'mesures.json').read_text(encoding='utf8'))
    log=(d/'jeu.log').read_text(encoding='utf8',errors='replace')
    windows=[(int(f),float(t),int(n),float(v),float(h)) for f,t,n,v,h in re.findall(
        r'mesure: vblank=(\d+) dt=(\S+) frames=(\d+) fps=(\S+) hz=(\S+)',log)]
    metrics=lambda x:stats([w[3] for w in x])
    interp=re.findall(r'interpolation: (\d+) in-between frames for (\d+) frames; .*VBlanks repeated (\d+), frames dropped (\d+)',log)
    summary=np.array(interp,dtype='int64').sum(0).tolist() if interp else None
    log_hd=re.findall(r'remaster: texturesHD=(\d+) yuv=(\d+) voisins=(\d+) absents=(\d+) videosHD=(\d+) erreurs=(\d+)',log)
    hd=dict(zip(['textures','surfaces_yuv','voisins','absents','transferts_films','erreurs'],map(int,log_hd[-1]))) if log_hd else None
    variants=re.findall(r'remaster: signatures_confirmees=(\d+)',log)
    if hd is not None and variants:hd['signatures_confirmees']=int(variants[-1])
    gpu=next((x for x in log.splitlines() if x.startswith('gpu: ')),None)
    exe=next((x for x in log.splitlines() if x.startswith('YKW3 native:')),None)
    missed=[int(x) for x in re.findall(r'grouped=\d+ missed=(\d+)',log)]
    mem=None
    if (d/'memoire.tsv').is_file():
        with (d/'memoire.tsv').open(encoding='ascii') as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        mem={k:stats([int(r[k]) for r in rows]) for k in ['privateMiB','residentMiB']}
    zones=Counter(p.read_text(encoding='utf8',errors='replace').splitlines()[0] for p in d.glob('*.zones') if p.stat().st_size>0)
    files=[p for p in d.glob('*.png') if not p.name.endswith('.plan.png') and not re.fullmatch(r'detail\d{13}',p.stem)]
    auto=sum(1 for _ in d.glob('adapt-*.zones'))
    sizes=Counter()
    for path in files:
        with Image.open(path) as im:
            sizes['%dx%d'%im.size]+=1
    tags=Counter()
    distinct=set()
    if (d/'profil'/'chargement.tsv').is_file():
        for row in (d/'profil'/'chargement.tsv').read_text(encoding='utf8').splitlines():
            p=row.split('\t')
            if p[0]=='image' and len(p)>=3:
                tags[p[1]]+=1
                distinct.add(p[2])
    return dict(essai=name,sha256_executable=data.get('sha256'),code_retour=data['exit'],duree=data['duree'],gpu=gpu,configuration=exe,
                presentation=swaps(d/'ecran.tsv'),jeu_fps=metrics(windows),vblank_hz=stats([w[4] for w in windows]),
                interpolation=dict(intermediaires=summary[0],source=summary[1],repetitions=summary[2],abandons=summary[3]) if summary else None,
                interruptions_perdues=max(missed,default=0),memoire=mem,remaster=hd,images_distinctes=len(distinct),
                sources_hd=tags,captures=sizes,adaptations_examinees=auto,ecrans=zones,son=sound(d/'jeu.wav'),
                anomalies=[l for l in log.splitlines() if any(q in l for q in ('fatal:','delai depasse','out of GPU memory','clic sans cible'))][:32],
                intervalles_300_vblanks=windows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('noms',nargs='+')
    p.add_argument('--sortie',type=Path)
    args=p.parse_args()
    tab=[]
    for name in args.noms:
        d=trial(name);tab.append(d)
        print(name,d['code_retour'],d['jeu_fps'],d['remaster'],d['son'])
    if args.sortie:
        args.sortie.parent.mkdir(parents=True,exist_ok=True)
        with args.sortie.open('x',encoding='utf8') as f:
            json.dump(tab,f,indent=2,ensure_ascii=False)
