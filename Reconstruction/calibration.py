"""Calibrate the stable differences between the game decoder and FFmpeg. Signatures are derived only from complete and orderly readings. Each different surface must have a 4:2.0 indicator associated with the statement. The comparison is on the three actual planes, not on their only output screen. Another run of the game then controls the choice of HD player."""
import argparse,json,re,struct,collections
from pathlib import Path
from test_folders import emplacement
import numpy as np
from movies import ANALYSIS,EXTRACT,frames,split
from check_movies import keys
from codec import WORK,ROOT,tex_hash
from deliver import SOURCE,ecrire
from game_movies import LOGO,OPEN

def signatures(planes):
    return tuple(int(tex_hash(a),16) for a in planes)
def differences(target,reference,raw):
    if signatures(reference)!=target:raise ValueError('Differing Reference Images')
    metrics=[]
    for src,ref in zip(raw,reference):
        delta=np.abs(np.frombuffer(src,'u1').astype('i2')-np.frombuffer(ref,'u1'))
        metrics.append((int(delta.max()),int(np.count_nonzero(delta)),int(delta.sum()),float(np.mean(delta))))
    return metrics
def analyser(folder,catalogue,tables,allowed):
    if not re.fullmatch('[a-zA-Z0-9_-]+',folder):raise ValueError(folder)
    base=emplacement(folder)
    trial=json.loads((base/'mesures.json').read_text('utf8'))
    args=trial['params']
    if trial['exit']!=0 or not args['temoins_video']:raise ValueError('The test must record the video plans')
    name=args['film_controle']
    info=catalogue[name]
    height=info['height']
    if name==LOGO:raise ValueError('The logo is in ordinary readings')
    trace=[tuple(map(int,l.split())) for l in (base/'profil/cinema.tsv').read_text('ascii').splitlines()]
    if any(len(r)!=11 or i!=r[0] for i,r in enumerate(trace,1)):raise ValueError('Incomplete tracks')
    offset=len(tables[LOGO]) if args['film_hote']=='ouverture' else 0
    count=info['frames']*(height//240)
    if len(trace)<offset+count:raise ValueError(f'{folder} suite incomplète {len(trace)} < {offset+count}')
    # No dropped frames or time inference. A complete stream must be
    # bracketed by exact images at the expected positions.
    if offset and any(r[5:8]!=a[0] for r,a in zip(trace,tables[LOGO])):raise ValueError('Different logo')
    part=trace[offset:offset+count]
    if part[0][5:8]!=tables[name][0][0] or part[-1][5:8]!=tables[name][-1][-1]:
        raise ValueError(f'{folder} vérifier la durée et les bornes')
    for j,r in enumerate(part):
        k=tables[name][j//(height//240)][j%(height//240)]
        if r[1]!=j%(height//240) or r[5:8] in allowed and r[5:8]!=k:
            raise ValueError(f'{name} ordre ou contenu incorrect au plan {j}')
    control={}
    with (base/'profil/decodage.yuv').open('rb') as f:
        while tag:=f.read(4):
            i,=struct.unpack('<I',tag)
            if i<1 or i>len(trace) or i in control:raise ValueError('Witness index')
            buf=f.read(144000)
            if len(buf)!=144000:raise EOFError(i)
            pixels=(buf[:96000],buf[96000:120000],buf[120000:])
            if signatures(pixels)!=trace[i-1][5:8]:raise ValueError(f'Témoin inattendu {i}')
            control[i]=pixels
    variants=[]
    details=[]
    exact={}
    for i,buf in enumerate(frames(EXTRACT/'mov'/(name+'.moflex'),info)):
        references=tuple(split(buf,height))[-(height//240):]
        for plane,target in enumerate(tables[name][i]):
            j=(height//240)*i+plane
            row=part[j]
            raw=row[5:8]
            if raw==target:continue
            if row[0] not in control:raise ValueError(f'Témoin manquant {i}, {plane}')
            diff=differences(target,references[plane],control[row[0]])
            # Keep the actual bytes for ALL variants. No inferred time offset
            # or substitution between similar-looking frames.
            exact.setdefault(raw,(i,plane,control[row[0]]))
            if exact[raw][2]!=control[row[0]]:raise ValueError('Ambiguous signature')
            variants.append((raw,target))
            details.append(dict(image=i,partie=plane,delta=diff))
    summary=dict(essai=folder,images=info['frames'],surfaces=count,variantes=len(variants),
                 max_par_plan=[max((q['delta'][j][0] for q in details),default=0) for j in range(3)],
                 max_MAE_par_plan=[round(max((q['delta'][j][3] for q in details),default=0),7) for j in range(3)],
                 max_pixels_par_plan=[max((q['delta'][j][1] for q in details),default=0) for j in range(3)])
    summary.update(collecte_hors_temps_reel=bool(args.get('hors_temps_reel')),surfaces_uniques=len(exact),hors_seuil_reutilisation=sum(max(e[3] for e in r['delta'])>.5 for r in details))
    print(name,summary,flush=True)
    ecrire(base/'etalonnage.json',json.dumps(dict(**summary,ecarts=details),indent=2,ensure_ascii=False))
    return name,variants,summary,exact

def faire(args):
    catalogue=json.loads((ANALYSIS/'mobiclip.json').read_text('utf8'))
    tables={n:keys(n,i['height'])for n,i in catalogue.items()}
    allowed={t for seq in tables.values() for row in seq for t in row}
    pairs={}
    reports={}
    direct={}
    for path in args.essais:
        name,changes,report,source_images=analyser(path,catalogue,tables,allowed)
        if source_images:direct[name]=source_images
        if name in reports:raise ValueError(name)
        reports[name]=report
        for source,target in changes:
            if source in allowed or target not in allowed:raise ValueError('Conflict with basic images')
            if pairs.setdefault(source,target)!=target:raise ValueError('Ambiguous variant')
    print(len(pairs),'correspondances supplémentaires uniques')
    if not args.integrer:return
    if not pairs:raise ValueError('Pas de variante')
    from ai import Anime
    from variants import produire
    # Close-looking frames do not qualify for a cache hit. Build a unique
    # image from the original three planes, regardless of the MAE above.
    net=Anime()
    for name in sorted(direct):
        info=produire(name,direct[name],net,args.cible)
        reports[name]['pack']=info
        print(name,info,flush=True)
    def key(t):return '{'+','.join(f'0x{x:016x}ULL'for x in t)+'}'
    content='// Generated from verified local decoder comparisons by Reconstruction/calibration.py.\n'
    for k,v in sorted(pairs.items()):content+='{'+key(k)+','+key(v)+'},\n'
    summary=dict(methode='Séquences complètes et ordonnées. Comparaison avec FFmpeg puis reconstruction directe des trois plans décodés par le jeu pour chaque variante. Le rapprochement sert uniquement à repérer la position dans le film.',
                 seuil_MAE_reutilisation=.5,reutilisations_approchees=0,
                 hors_seuil=sum(d['hors_seuil_reutilisation'] for d in reports.values()),
                 surfaces_directes=sum(len(x) for x in direct.values()),
                 variantes=len(pairs),films=reports)
    ecrire(SOURCE/'runtime/src/video/film_matches.inc',content)
    ecrire(ROOT/'rapports/etalonnage.json',json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('essais',nargs='+',help='Essais complets avec --temoins-video et --film-controle')
    parser.add_argument('--integrer',action='store_true',help='Générer les variantes HD depuis le jeu et la table de position C++')
    parser.add_argument('--cible',type=Path,default=ROOT/'YoKaiWatch3/HD')
    faire(parser.parse_args())
