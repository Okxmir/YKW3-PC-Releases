"""Local check of the stereo mix of the opening against its cartridge track. The analyzed output is that of the game mixer, before SDL's output line. No microphone or other application capture occurs here."""
from pathlib import Path
import argparse, json, subprocess, wave
import numpy as np
from codec import EXTRACT, WORK

RATE = 32728
TRACK = 'yw3_evop_0003_en.dspadpcm.bcstm'
THRESHOLD = -50.

def source():
    song = EXTRACT/'snd'/'product'/'stream'/TRACK
    data = subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','stream=codec_name,channels,sample_rate,duration_ts','-of','json',str(song)])
    s, = json.loads(data)['streams']
    if (s['codec_name'],s['channels'],int(s['sample_rate'])) != ('adpcm_thp_le',2,RATE):
        raise ValueError('Codec or unexpected audio format')
    raw = subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(song),
                                   '-map','0:a:0','-c:a','pcm_s16le','-f','s16le','-'])
    if len(raw) != 4*int(s['duration_ts']):raise ValueError('Incomplete reference path')
    return np.frombuffer(raw,'<i2').reshape(-1,2).astype('float64')

def extraire(f):
    with wave.open(str(f),'rb') as wav:
        if (wav.getframerate(),wav.getsampwidth(),wav.getnchannels()) != (RATE,2,2):
            raise ValueError('The profile must retain native stereo')
        return np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(-1,2).astype('float64')

def chercher(record,left,right,reference):
    """Standardized centered correlation on all valid window positions."""
    left=max(0,left)
    y=record[left:right]
    x=reference-reference.mean()
    n=len(reference)
    if not n or len(y)<n:raise ValueError('Extract shorter than the reference')
    q=1<<(len(y)-1).bit_length()
    product=np.fft.irfft(np.fft.rfft(y,q)*np.fft.rfft(x,q).conj(),q)[:len(y)-n+1]
    def sommes(d):
        c=np.r_[0,np.cumsum(d)]
        return c[n:]-c[:-n]
    energy=sommes(y*y)-sommes(y)**2/n
    r=product/np.sqrt(np.maximum(energy,1.)*np.maximum((x*x).sum(),1.))
    j=int(r.argmax())
    return left+j,float(min(1.,r[j]))

def mesurer(original,played):
    # The window selection depends solely on the cartridge, never on a good match.
    # Do not reward silence. Test all full seconds above the floor on both tracks.
    rang=range(len(original)//RATE)
    valid=[]
    for sec in rang:
        level=original[sec*RATE:(sec+1)*RATE].std(axis=0)/32768.
        if np.all(level >= 10**(THRESHOLD/20)):valid.append(sec)
    if len(valid)<80 or 10 not in valid:raise ValueError('Not enough music')
    points=[]
    for channel in (0,1):
        a,b=10*RATE,11*RATE
        base,r=chercher(played[:,channel],a,b+16*RATE,original[a:b,channel])
        offset=base-a
        for sec in valid:
            i,j=sec*RATE,(sec+1)*RATE
            start,score=chercher(played[:,channel],i+offset-RATE//4,j+offset+RATE//4,original[i:j,channel])
            points.append((sec,channel,start-i,score))
    lags=[v[2] for v in points]
    scores=[v[3] for v in points]
    n=len(points)//2
    channels=[v[2] for v in points[:n]]
    distance=max(abs(k-v[2]) for k,v in zip(channels,points[n:],strict=True))
    return dict(piste=TRACK,frequence_hz=RATE,echantillons_par_canal=len(original),
        methode='Corrélation centrée normalisée avec la source décodée, par seconde entière et par canal. Prise avant SDL.',
        seuil_dbfs=THRESHOLD,secondes_par_canal=len(valid),premiere_seconde=valid[0],
        fin_exclue=valid[-1]+1,secondes_entieres_sous_seuil=[k for k in rang if k not in valid],
        fenetres=len(points),correlation_min=round(min(scores),9),correlation_mediane=round(float(np.median(scores)),9),
        position_initiale_mix=min(lags),variation_echantillons=max(lags)-min(lags),
        variation_ms=round(1000*(max(lags)-min(lags))/RATE,4),ecart_canaux_max_echantillons=distance,
        plus_faible_correlation_sec=points[scores.index(min(scores))][0])

def synchronisation(folder,stats):
    """Match the first presentation of a known movie frame to the SDL stream.

    A pair of successive stereoscopic views is one instant. Ignore ambiguous
    (including solid black) image IDs. SDL reports queued *source* bytes.
    These events measure the software pipeline ahead of device buffering.
    """
    import csv
    from collections import defaultdict
    def lire(file):
        with (folder/file).open('r',encoding='ascii',newline='') as f:
            yield from csv.reader(f,delimiter='\t')
    info=json.loads((WORK/'analyses/mobiclip.json').read_text('utf8'))
    logo=info['yw3_evlg_0000']['frames']
    movie=info['yw3_evop_0003_eu']
    n=movie['frames']
    if (logo,n,movie['avg_frame_rate'])!=(260,4230,'48/1'):
        raise ValueError('Unexpected openness')
    chronology=[tuple(map(int,row[:5])) for row in lire('profil/cinema.tsv')]
    if len(chronology)!=logo+n or any(row[0]!=k+1 or row[2]!=1 for k,row in enumerate(chronology)):
        raise ValueError('Incomplete chronology for sound and image comparison')
    ids=defaultdict(set)
    for code,first,last in lire('profil/projection.tsv'):
        l,r=int(first),int(last)
        if l>logo and code!='0' and l<=r<=logo+n and (l-logo-1)//2==(r-logo-1)//2:
            ids[code].add((l-logo-1)//2)
    visible={}
    swaps=lire('ecran.tsv')
    if next(swaps)!=['consomme_ns','presente_ns','ecran','succes','image_rgb']:
        raise ValueError('Unrecognized presentation header')
    for consumed,display,mode,ok,code in swaps:
        if ok!='1' or code not in ids or len(ids[code])!=1:continue
        pos,=ids[code]
        if stats['premiere_seconde']*24<=pos<stats['fin_exclue']*24:
            visible.setdefault(pos,int(display))
    bound=24*(stats['fin_exclue']-stats['premiere_seconde'])
    if len(visible)<.95*bound:raise ValueError('Too few audio-video comparison points')
    positions,times=np.array(list(visible.items()),dtype=np.int64).T
    if np.min(np.diff(positions))<=0 or np.min(np.diff(times))<=0:
        raise ValueError('Order of presentation of non-growing images')
    queue=lire('jeu.wav.tsv')
    if next(queue)!=['temps_ns','premier','taille','file','actif','insertion']:
        raise ValueError('SDL file header not recognized')
    events=np.array(list(queue),dtype=np.int64)
    if (len(events)<2 or events.shape[1]!=6 or np.min(np.diff(events[:,0]))<=0 or
            not np.all(events[1:,1]==events[:-1,1]+events[:-1,2]) or events[:,3].min()<0):
        raise ValueError('Discontinuous audio telemetry')
    with wave.open(str(folder/'jeu.wav'),'rb') as wav:
        if events[-1,1]+events[-1,2]!=wav.getnframes():
            raise ValueError('Duration of the mix and journal of incoherent insertions')
    i=np.searchsorted(events[:,0],times,side='right')-1
    if i[0]<0 or i[-1]>=len(events)-1:raise ValueError('Enregistrement audio trop court')
    samples=events[i]
    age_ms=(times-samples[:,0])/1e6
    elapsed=(samples[:,1]-samples[:,3]-stats['position_initiale_mix'])*1000/RATE
    # Interpolate no further than the end of the last known submission.
    # Do not project silent time across a paused or empty queue.
    available=(samples[:,3]+samples[:,2])*1000/RATE
    elapsed+=np.where(samples[:,4]==1,np.minimum(age_ms,available),0.)
    delta=elapsed-positions*1000./24.
    active=events[i[0]:i[-1]+1]
    if np.any(active[:,5]!=1):
        raise ValueError('Audio packages ignored or refused during opening')
    def serie(a):
        return {k:round(float(q),3) for k,q in zip(('min','p05','mediane','p95','max'),np.percentile(a,[0,5,50,95,100]))}
    early=delta[positions<positions[0]+24*5]
    late=delta[positions>positions[-1]-24*5]
    return dict(methode='Mix produit moins la file SDL à la première présentation de chaque image identifiée. Une valeur négative indique un son en retard sur le temps vidéo nominal. Mesure logicielle avant la dalle et les haut-parleurs.',
        instants_identifies=len(positions),instants_possibles=bound,images_par_seconde=24,
        frequences_mesurees_hz=RATE,echantillons_par_paquet=int(np.median(active[:,2])),
        paquets=int(len(active)),insertions_refusees=int((active[:,5]!=1).sum()),
        recharges=int(((active[:,3]==0)&(active[:,4]==1)).sum()),file_ms=serie(active[:,3]*1000/RATE),
        delai_observation_ms=serie(age_ms),ecart_mix_image_ms=serie(delta),
        variation_entre_5s_ms=round(float(np.median(late)-np.median(early)),3))

def verifier(dossier):
    stats=mesurer(source(),extraire(dossier/'jeu.wav'))
    if (stats['correlation_min']<0.98 or stats['variation_echantillons']>1 or stats['ecart_canaux_max_echantillons']>1):
        raise ValueError('Écart avec la piste de référence '+str(stats))
    if (dossier/'jeu.wav.tsv').is_file():stats['synchronisation']=synchronisation(dossier,stats)
    return stats

def autoverification():
    # Negative controls also check the rounding and detection thresholds.
    base=source()
    start=RATE*2+21
    target=np.concatenate([np.zeros((start,2)),base*.53,np.zeros((RATE,2))])
    first=mesurer(base,target)
    if first['position_initiale_mix']!=start or first['variation_echantillons']!=0 or first['correlation_min']<.99999:
        raise AssertionError(first)
    changed=target.copy()
    pos=45*RATE+start
    changed[pos+7:,1]=target[pos:-7,1]
    shifted=mesurer(base,changed)
    if shifted['variation_echantillons']!=7 or shifted['ecart_canaux_max_echantillons']!=7:raise AssertionError(shifted)
    changed[pos:pos+RATE]=0
    dropout=mesurer(base,changed)
    if dropout['correlation_min']>.8:raise AssertionError(dropout)
    print('Gain, origin, slide of seven samples and silence controlled.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--essai')
    p.add_argument('--autocontrole',action='store_true')
    opt=p.parse_args()
    if not (opt.essai or opt.autocontrole):p.error('Indiquer un essai du film d’ouverture')
    if opt.autocontrole:autoverification()
    if opt.essai:
        from test_folders import emplacement
        d=emplacement(opt.essai)
        print(json.dumps(verifier(d),indent=2,ensure_ascii=False))
