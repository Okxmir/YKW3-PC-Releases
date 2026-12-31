"""Visual and chronological verification with the recompiled cartridge decoder. The temporary profile presents each feed to the opening player without changing the user's game. This control does not validate the trigger in the script, nor the audio tracks of the six substituted videos."""
import argparse, csv, json, re, subprocess, sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from check_movies import keys,ANALYSIS
from measurements import trial
from check_audio import verifier as verifier_musique
from cutscenes import HEADER,ENTRY
from variants import MAGIC
from movies import EXTRACT
from test_folders import emplacement,racine
from deliver import ROOT,WORK,DIST,PROOF,ecrire,digest

LOGO='yw3_evlg_0000'
OPEN='yw3_evop_0003_eu'

def commandes(name,seconds):
    if name.startswith('yw3_evbt_'):
        # The opening player uses a separate, longer lyrics track. The
        # independent intro reader plays the actual video from end to end.
        # Only skip the normal opening AFTER the tested stream has ended.
        return ('wait 150;shot debut;wait 391;shot passage;wait 530;shot etape;'
                'wait 1020;shot milieu;wait 862;shot suite;wait 835;shot fin;wait 400;shot suivant;'
                'wait 308;shot avant;wait 180;hold a 12;until titre 2300;wait 160;shot titre;wait 95;quit')
    pos=735
    seq=['wait 150','shot logo','wait 285','shot initialisation','wait 300','shot debut']
    for point,label in [(0.23,'etape'),(0.52,'milieu'),(0.71,'suite'),(0.90,'fin')]:
        frame=round(620+59.83*seconds*point)
        if frame<=pos:raise ValueError('Duration of the film')
        seq.extend([f'wait {frame-pos}','shot '+label])
        pos=frame
    seq+=['until titre 2300','wait 160','shot titre','wait 95','quit']
    return ';'.join(seq)

def progression(expected,actual,vues=1):
    """Match the data, not a local index that can point to another copy of a repeated image."""
    indices=defaultdict(list)
    for i,k in enumerate(expected):indices[k].append(i)
    seen=set()
    last=-1
    same=0
    unknown=[]
    greatest=0
    descents=[]
    for i,k in enumerate(actual):
        slots=indices.get(k)
        if not slots:
            unknown.append(i)
            continue
        j=bisect_right(slots,last)
        if j==len(slots):
            if last>=0 and expected[last]==k:same+=1
            else:descents.append(i)
            continue
        nxt=slots[j]
        seen.add(nxt)
        greatest=max(greatest,nxt-last-1)
        last=nxt
    if vues not in (1,2) or (len(expected)%vues):raise ValueError('Nombre de vues non entier')
    missing=[]
    partial=0
    for i in range(0,len(expected),vues):
        n=sum((i+j) in seen for j in range(vues))
        if not n:missing.append(i//vues)
        elif n!=vues:partial+=1
    return dict(attendues=len(expected),observees=len(actual),situees=len(seen),
                instants_omis=len(missing),instants_incomplets=partial,premiers_instants_omis=missing[:24],
                non_observees=len(expected)-len(seen),repetitions_excedentaires=same,
                plus_grand_saut=max(greatest,len(expected)-last-1),
                hors_ordre=len(descents),inconnues=len(unknown),
                anomalies=(unknown+descents)[:12])

def lecture_mobile(name,info):
    # The first descriptor of these eight files starts after the 14-byte
    # sync header. Type 3 with layout zero is alternating left/right views.
    with (EXTRACT/'mov'/(name+'.moflex')).open('rb') as f:h=f.read(29)
    if h[:2]!=b'L2' or (h[14],h[15]) not in ((3,13),(1,12)):raise ValueError(name)
    if h[14]==3 and h[28]!=0:raise ValueError('Stereoscopic layout')
    views=2 if h[14]==3 else 1
    if info['frames']%views or int.from_bytes(h[22:24],'big')!=info['width'] or int.from_bytes(h[24:26],'big')!=info['height']:
        raise ValueError('Film size or count')
    rate=int.from_bytes(h[18:20],'big')/int.from_bytes(h[20:22],'big')/views
    times=info['frames']//views
    if abs(times/rate-info['seconds'])>.001:raise ValueError('Video Cadence')
    return dict(vues_par_instant=views,images_decodees=info['frames'],instants=times,cadence=rate)

def variantes_hd(streams):
    direct={}
    for name in streams:
        path=DIST/'HD'/(name+'.yvc')
        if not path.is_file():continue
        with path.open('rb') as f:
            magic,n,sz=HEADER.unpack(f.read(HEADER.size))
            if magic!=MAGIC or sz!=ENTRY.size or not 1<=n<=90000:raise ValueError(name)
            for _ in range(n):
                y,u,v,_,_,i,part,_crc=ENTRY.unpack(f.read(ENTRY.size))
                direct[path.name,i,part]=((y,u,v),streams[name][i][part])
    return direct

def intervalles(profil,rows,debut,longueur,vues):
    """Reception time by YUV converter, distinct from GPU presentation."""
    raw=(profil/'instants.tsv').read_text('ascii').splitlines()
    points=[]
    for i,(line,row) in enumerate(zip(raw,rows,strict=True),1):
        seq,ns=map(int,line.split())
        if seq!=i or ns<=0 or points and ns<points[-1]:raise ValueError('Decoder timing')
        if row[1]==0:points.append(ns)
    frames=points[debut:debut+longueur:vues]
    if len(frames)!=longueur//vues or len(frames)<2:raise ValueError('Flow Chronology')
    ms=[(b-a)*.000001 for a,b in zip(frames,frames[1:])]
    ordered=sorted(ms)
    quantile=lambda q:round(ordered[round(q*(len(ordered)-1))],3)
    return dict(instants=len(frames),duree_du_premier_au_dernier_s=round((frames[-1]-frames[0])/1e9,4),
                mediane_ms=quantile(.5),p95_ms=quantile(.95),p99_ms=quantile(.99),maximum_ms=quantile(1),
                mesure='Réception YUV de la première vue de chaque instant, en incluant la mise en mémoire tampon')

def inspecter(folder,name,streams,catalogue):
    d=emplacement(folder)
    cfg=json.loads((d/'mesures.json').read_text('utf8'))['params']
    if not cfg['defaut'] or cfg.get('hors_temps_reel') or cfg['film_controle']!=name or cfg['vanille'] or cfg['packs']:
        raise ValueError(f'{folder} configuration de test')
    result=trial(folder)
    syslog=result['remaster']
    if result['code_retour'] or result['anomalies'] or result['presentation']['echecs'] or result['interruptions_perdues']:
        raise ValueError((folder,result['code_retour'],result['anomalies']))
    taille=1 if catalogue[name]['height']==240 else 2
    short=cfg['film_hote']=='logo'
    if short!=name.startswith('yw3_evbt_'):raise ValueError('Lecteur incompatible '+name)
    extra=('passage','suivant','avant') if short else ('logo','initialisation')
    for shot in ('debut','etape','milieu','suite','fin','titre')+extra:
        if not (d/(shot+'.png')).is_file():raise FileNotFoundError(shot)
    if set(result['captures'])!={'1920x1080'} or (d/'titre.zones').read_text().splitlines()[0]!='titre':
        raise ValueError(f'{folder} format ou retour au titre')
    rows=[]
    for i,line in enumerate((d/'profil/cinema.tsv').read_text('ascii').splitlines(),1):
        a=tuple(map(int,line.split()))
        if len(a)!=11 or i!=a[0] or a[2] not in (0,1) or a[3] not in (0,1,2) or bool(a[3])!=(a[5:8]!=a[8:11]):
            raise ValueError((folder,i,'relevé vidéo'))
        rows.append(a)
    if len(rows)!=syslog['surfaces_yuv'] or sum(q[3]==1 for q in rows)!=syslog['voisins'] or sum(q[3]==2 for q in rows)!=syslog.get('signatures_confirmees',0):
        raise ValueError('Traces and Diary Disagree')
    # A two-screen film starts at the first pair. For a one-screen film
    # the logo sequence and the opening are checked together. No assumption
    # about the number of logo frames that reached the conversion stage.
    grouped=[]
    for row in rows:
        if row[1]==0:grouped.append([])
        if not grouped or row[1]!=len(grouped[-1]) or row[1]>=taille:
            raise ValueError((folder,row[0],'ordre des plans'))
        grouped[-1].append(row[8:11])
    following={}
    views=lecture_mobile(name,catalogue[name])['vues_par_instant']
    if short:
        # Count every expected frame of the tested stream. The short
        # opening excerpt after the test has its own exact sequence.
        n=len(streams[name])
        if len(grouped)<=n or len(grouped)>n+len(streams[OPEN]):raise ValueError('Monitoring period')
        tail=streams[OPEN][:len(grouped)-n]
        attended=streams[name]+tail
        position=progression(streams[name],list(map(tuple,grouped[:n])),views)
        following=progression(tail,list(map(tuple,grouped[n:])))
        if position['non_observees'] or following['non_observees']:raise ValueError('Film incomplet '+folder)
    else:
        attended=streams[LOGO]+streams[name]
        position=progression(attended,list(map(tuple,grouped)),views)
    if position['instants_incomplets'] or position['instants_omis']*views!=position['non_observees']:
        raise ValueError('Pairs of incomplete views')
    if taille==2:
        pivot=next(i for i,s in enumerate(grouped) if len(s)==2)
        if any(len(s)!=2 for s in grouped[pivot:]):raise ValueError('Alternative video plans')
    # The GPU may reuse a previous transfer. It is not expected to upload
    # every black frame again. Every image requested from the pack must have
    # occurred in the decoder and in the film. Count uploads separately.
    accepted={q[8:11] for q in rows if q[2]}
    variants=variantes_hd(streams)
    entries=set(variants.values())
    observed={(q[5:8],q[8:11]) for q in rows if q[2] and q[3]==2}
    if not observed.issubset(entries):raise ValueError('Native signature without HD variant')
    used=set()
    direct=0
    expected_parts={key for entry in attended for key in entry}
    transfers=[]
    with (d/'profil/chargement.tsv').open('r',encoding='utf8') as f:
        for row in csv.reader(f,delimiter='\t'):
            if row[0]=='film':
                _,path,ID,part=row
                if path.endswith('.yvc'):
                    pair=variants[path,int(ID),int(part)]
                    if pair not in observed:raise ValueError('Different image of decoded planes')
                    used.add(pair)
                    direct+=1
                elif not path.endswith('.yhv'):raise ValueError(path)
                transfers.append(streams[Path(path).stem][int(ID)][int(part)])
    if not transfers:raise ValueError('No reading since the pack')
    uploads_invalid=sum(k not in accepted or k not in expected_parts for k in transfers)
    clock=None
    if not any(position[k] for k in ('non_observees','hors_ordre','inconnues','repetitions_excedentaires')):
        clock=intervalles(d/'profil',rows,0 if short else len(streams[LOGO]),len(streams[name]),views)
    bad=syslog['erreurs']+syslog['absents']+uploads_invalid+position['inconnues']+position['hors_ordre']
    return dict(essai=folder,lecteur=cfg['film_hote'],sortie_lecteur=('fin automatique, puis A sur le film suivant' if short else 'automatique'),
                sha256=result['sha256_executable'],original=name==OPEN,
                secondes=result['duree'],lecture=syslog,chronologie=position,reception_yuv=clock,debut_ouverture_suivante=following,
                surfaces_lues=len(transfers),surfaces_non_conformes=uploads_invalid,
                variantes_lues=direct,variantes_distinctes_lues=len(used),variantes_distinctes_decodees=len(observed),
                correspondances_exactes=sum(bool(r[2]) and not r[3] for r in rows),
                correspondances_visuelles=sum(r[3]==1 for r in rows),
                correspondances_calibrees=sum(r[3]==2 for r in rows),
                sortie=result['captures'],son_ouverture=result['son'] if name==OPEN else None,
                musique_ouverture=verifier_musique(d) if name==OPEN else None,
                memoire_privee_max_Mio=result['memoire']['privateMiB']['maximum'],
                ecarts=bad)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dossier',required=True,help="Préfixe inédit des noms d'essai")
    parser.add_argument('--exe',type=Path,default=DIST/'YoKaiWatch3.exe')
    parser.add_argument('--rom',type=Path,help='Cartouche locale pour une installation de vérification séparée')
    parser.add_argument('--film',nargs='+',help='Par défaut, tous les films. Le logo précède chaque film.')
    parser.add_argument('--relire',action='store_true',help='Relire les journaux sans relancer le jeu')
    parser.add_argument('--sortie',type=Path)
    opt=parser.parse_args()
    if not re.fullmatch('[A-Za-z0-9_-]+',opt.dossier):raise ValueError(opt.dossier)
    data=json.loads((ANALYSIS/'mobiclip.json').read_text('utf8'))
    plan=[OPEN]+[n for n in data if n not in (OPEN,LOGO)]
    streams={n:keys(n,i['height']) for n,i in data.items()}
    if not all(len(k)==data[n]['frames'] for n,k in streams.items()):raise ValueError('Table of films')
    todo=opt.film or plan
    if len(set(todo))!=len(todo) or not set(todo).issubset(plan):raise ValueError(todo)
    results={}
    for name in todo:
        folder=f'{opt.dossier}-{plan.index(name)+1}'
        if not opt.relire:
            seconds=data[name]['seconds']
            cmd=[sys.executable,'-X','utf8','-u',ROOT/'Reconstruction/trial.py',folder,
                 '--exe',opt.exe,'--defaut','--f10','--film-controle',name,'--commandes',
                 commandes(name,seconds),'--duree',str(round(seconds*2)+147)]
            if opt.rom:cmd.extend(['--rom',str(opt.rom.resolve(strict=True))])
            if name.startswith('yw3_evbt_'):cmd.extend(['--film-hote','logo'])
            if name!=OPEN:cmd.append('--sans-son')
            else:cmd.append('--son-detail')
            print(folder,name,flush=True)
            subprocess.run(cmd,check=True)
        s=results[name]=inspecter(folder,name,streams,data)
        print(name,s['chronologie'],s['lecture'],s['ecarts'],flush=True)
    ids={s['sha256'] for s in results.values()}
    if len(ids)!=1 or not opt.relire and digest(opt.exe) not in ids:raise ValueError('Incoherent binary')
    total=lambda k:sum(s[k] for s in results.values())
    complet=set(todo)==set(plan)
    cadence={name:lecture_mobile(name,info) for name,info in data.items()}
    report=dict(cadences=cadence,instants_source=sum(v['instants'] for v in cadence.values()),
                variantes_lues=total('variantes_lues'),methode="Lecteurs de démarrage du jeu recompilé, profils de contrôle indépendants. "
                "La chronologie comprend le logo, sauf pour les deux films musicaux lancés avant l’ouverture. Seul le flux vidéo change "
                "dans un profil d’essai, sans valider le scénario, les paroles ou le son associé. "
                "Les images non observées en temps réel sont comptées séparément des erreurs de sélection HD.",
                integral=complet,films=len(results)+1,nom_logo=LOGO,ouvertures=len(results),
                exactes=total('correspondances_exactes'),calibrees=total('correspondances_calibrees'),voisines=total('correspondances_visuelles'),
                lectures=total('surfaces_lues'),erreurs=total('ecarts'),essais=results)
    output=opt.sortie or racine()/(opt.dossier+'-films.json')
    if not (output.resolve().is_relative_to(ROOT) or output.resolve().is_relative_to(racine().resolve())):
        raise ValueError(output)
    if output.resolve()==PROOF/'films-jeu.json' and (not complet or report['erreurs'] or
           any(s['chronologie']['situees']<0.92*s['chronologie']['attendues'] for s in results.values())):
        raise ValueError('Incomplete check. Choose another destination for diagnosis.')
    ecrire(output,json.dumps(report,ensure_ascii=False,indent=2))
    print(report['films'],'films,',report['exactes'],'exactes,',report['calibrees'],'calibrées,',report['voisines'],'voisines,',report['erreurs'],'écarts')
    if report['erreurs']:raise ValueError('Difference with reference videos')

if __name__=='__main__':main()
