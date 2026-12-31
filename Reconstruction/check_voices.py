"""Checks which cartridge track was actually played in the plane scene."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from cartridges import CODES,carte
from check_audio import extraire,chercher,RATE
from test_folders import emplacement
from deliver import PROOF,ecrire,digest

CUE='ev01_0300'
DUREE=19
DEPARTS=dict(en='depart163',fr='frNeuf163',it='itDebut163',de='deNeuf163',es='esNeuf163')

def piste(lg):
    source=carte(lg)/'extrait/romfs/snd/product/stream'/(CUE+'_'+lg+'.dspadpcm.bcstm')
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
             '-show_entries','stream=codec_name,channels,sample_rate','-of','json',str(source)])
    s,=json.loads(raw)['streams']
    if (s['codec_name'],s['channels'],int(s['sample_rate']))!=('adpcm_thp_le',2,RATE):raise ValueError(lg)
    pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(source),
                   '-map','0:a:0','-c:a','pcm_s16le','-f','s16le','-'])
    samples=np.frombuffer(pcm,'<i2').reshape(-1,2).astype('float64')
    if len(samples)<DUREE*RATE:raise ValueError('Extrait incomplet '+lg)
    return samples,dict(fichier=source.name,sha256=digest(source),echantillons_par_canal=len(samples))

def mesurer(wav,ref):
    # Each language, including the four competing tracks, benefits from:
    # The script does not read the language of the game.
    candidat=ref.mean(axis=1)
    mono=wav.mean(axis=1)
    step=8
    t,_=chercher(mono[::step],(len(mono)-50*RATE)//step,len(mono)//step,candidat[:3*RATE:step])
    debut,_=chercher(mono,t*step-64,t*step+3*RATE+64,candidat[:3*RATE])
    if debut+DUREE*RATE>len(wav):raise ValueError('Remaining duration of the scene insufficient')
    scores=[]
    offsets=[]
    for seconde in range(DUREE):
        frame=seconde*RATE
        centered=debut+frame
        ligne=[]
        retards=[]
        for c in (0,1):
            son=ref[frame:frame+RATE,c]
            if son.std()<32:raise ValueError('Second silent reference')
            pos,r=chercher(wav[:,c],centered-1800,centered+RATE+1800,son)
            if not np.isfinite(r):raise ValueError('Undefined coefficient')
            ligne.append(r)
            retards.append(pos-centered)
        scores.append(ligne)
        offsets.append(retards)
    return dict(debut_s=round(debut/RATE,5),moyenne=round(float(np.mean(scores)),7),
                minimum=round(float(np.min(scores)),7),correlations=np.round(scores,6).tolist(),decalages=offsets)

def controler(essais):
    binaires=json.loads((PROOF/'liaison.json').read_text('utf8'))['build']
    jeu=binaires['yokaiwatch3.exe']['sha256']
    pistes={lg:piste(lg) for lg in CODES}
    if len({s['sha256'] for _,s in pistes.values()})!=5:raise ValueError('Il faut cinq enregistrements distincts')
    report=dict(executable=jeu,piste=CUE,hz=RATE,canaux=2,secondes_par_edition=DUREE,
                sources={lg:s for lg,(_,s) in pistes.items()},lectures={})
    for lg in CODES:
        t=emplacement(essais[lg])
        mesures=json.loads((t/'mesures.json').read_text('utf8'))
        if mesures['sha256']!=jeu or mesures['exit']!=0 or not (t/'avion3.png').is_file():raise ValueError(t)
        played=extraire(t/'jeu.wav')
        valeurs={n:mesurer(played,p) for n,(p,_) in pistes.items()}
        ordre=sorted(valeurs,key=lambda n:valeurs[n]['moyenne'],reverse=True)
        winner,second=ordre[:2]
        marge=valeurs[winner]['moyenne']-valeurs[second]['moyenne']
        print(lg,'lecture',winner,'moyenne',valeurs[winner]['moyenne'],'minimum',valeurs[winner]['minimum'],
              'deuxième',second,valeurs[second]['moyenne'],flush=True)
        if winner!=lg or valeurs[winner]['moyenne']<.98 or valeurs[winner]['minimum']<.82 or marge<.15:
            raise ValueError('La lecture du jeu ne distingue pas la langue attendue '+lg)
        report['lectures'][lg]=dict(essai=essais[lg],meilleure_correspondance=winner,
              marge=round(marge,6),autres_moyennes={n:valeurs[n]['moyenne'] for n in ordre[1:]},**valeurs[winner])
    ecrire(PROOF/'voix-eu.json',json.dumps(report,indent=2,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--essai',action='append',default=[],help='ex. fr=EssaiFrancais')
    noms=DEPARTS.copy()
    for pair in p.parse_args().essai:
        lg,n=pair.split('=',1)
        if lg not in CODES:raise ValueError(lg)
        noms[lg]=n
    controler(noms)
