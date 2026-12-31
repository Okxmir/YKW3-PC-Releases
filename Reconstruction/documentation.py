"""Installs the offline guide, its catch and read reports."""
import argparse, csv, json, re
from collections import Counter
from measurements import trial
from test_folders import emplacement
from deliver import digest
from pathlib import Path
from PIL import Image
from deliver import WORK,PROOF,DIST,BUILD,copier,ecrire
from package_build import SRC,FICHES,OUTILS,lecture

DOC=DIST/'Documentation'
ALBUM=SRC/'scenarios/gallery.json'
COMPARAISONS=('pack','carte','film','pad','livre','score')

def photos():
    entries=lecture(ALBUM)
    assert len(entries)==len(set(row['nom'] for row in entries))
    sources=[]
    for row in entries:
        name=row['nom']
        if not re.fullmatch('[a-z0-9-]+',name):raise ValueError(name)
        for k in ('essai','image'):
            if not re.fullmatch('[a-zA-Z0-9_-]+',row[k]):raise ValueError(row[k])
        p=BUILD/'illustrations' if row['essai']=='illustrations' else emplacement(row['essai'])
        src=p/(row['image']+'.png')
        with Image.open(src) as im:
            if im.format!='PNG' or im.size!=dict(icone=(192,192),panneau=(1040,620),reglages=(1040,620)).get(name,(1920,1080)):
                raise ValueError(f'Format de {name} {im.size}')
            im.verify()
        sources.append((src,DOC/'Images'/(name+'.png')))
    # Validate the complete list before publishing changes to the gallery.
    for src,dest in sources:copier(src,dest)
    return entries

def comparaisons(entries):
    """Match actual frames using unmodified PICA signatures and touch layouts."""
    items={r['nom']:r for r in entries}
    report={}
    for key in COMPARAISONS:
        records=[items[name+'-'+key] for name in ('sans','avec')]
        runs=[]
        layers=[]
        layouts=[]
        for r in records:
            base=emplacement(r['essai'])
            with (base/(r['image']+'.tsv')).open('r',encoding='ascii') as f:
                layers.append(list(csv.DictReader(f,delimiter='\t')))
            layouts.append((base/(r['image']+'.zones')).read_text('utf8'))
            runs.append(trial(r['essai']))
        if any(t['code_retour'] or t['anomalies'] for t in runs):raise ValueError('Essai incomplet '+key)
        if runs[0]['sha256_executable']!=runs[1]['sha256_executable']:raise ValueError('Deux programmes différents '+key)
        lo,hi=(r['remaster'] for r in runs)
        if lo['textures'] or lo['transferts_films'] or not hi['textures']:raise ValueError('Réglage HD incorrect '+key)
        if hi['erreurs'] or hi['absents'] or key=='film' and hi['transferts_films']<10:raise ValueError('Lecteur '+key)
        if not layouts[0] or layouts[0]!=layouts[1]:raise ValueError('Commandes différentes '+key)
        def signature(table):
            return Counter((r['screen'],r['hash'],r['w'],r['h'],r['fmt']) for r in table)
        if not layers[0] or signature(layers[0])!=signature(layers[1]):raise ValueError('Plans différents '+key)
        info=dict(executable=runs[0]['sha256_executable'],commandes_identiques=True,mode=layouts[0].splitlines()[0],
                  sources=len(layers[0]),captures={r['nom']:digest(DOC/'Images'/(r['nom']+'.png')) for r in records})
        if len(set(info['captures'].values()))!=2:raise ValueError('Captures identiques '+key)
        if key=='film':
            movie=[r for r in layers[0] if r['screen']=='0' and r['w']=='512' and r['fmt']=='1']
            if len(movie)!=1:raise ValueError('Film image')
            info['surface_RGB8']=movie[0]['hash']
        report[key]=info
    ecrire(PROOF/'comparaisons.json',json.dumps(report,indent=2,ensure_ascii=False))
    return report

def chronologie(tpl,tests):
    valeurs={}
    for code in ('fr','en'):
        d=tests['lancements'][code]
        t=d['chronologie_s']
        if (d['langues_presentes']!=[code] or d['edition']!=code or
            d['pack_installe_au_clic']!=(code=='fr') or
            not 0<t['titre']<t['journal']<=d['secondes']+0.25 or
            ('pack' in t)!=(code=='fr') or (code=='fr' and not 0<t['pack']<t['titre'])):
            raise ValueError('Durées de lancement non vérifiées '+code)
        for etape in ('titre','journal'):
            valeurs[etape.upper()+'_'+code.upper()]=str(round(t[etape]))
    fr=tests['lancements']['fr']
    valeurs['TAILLE_FR']=format(fr['octets_complement']/2**30,'.2f').replace('.',',')
    valeurs['PACK_FR']=str(round(fr['chronologie_s']['pack']))
    for k,v in valeurs.items():
        key='@@'+k+'@@'
        if tpl.count(key)!=1:raise ValueError('Durée manquante '+k)
        tpl=tpl.replace(key,v)
    if '@@' in tpl:raise ValueError('Incomplete guide')
    return tpl

def guide():
    rows=photos()
    tpl=chronologie((SRC/'Guide.html').read_text('utf8'),lecture(PROOF/'europe.json'))
    if set(re.findall(r'data-pair="([a-z]+)"',tpl))!=set(COMPARAISONS):raise ValueError('Compare buttons')
    pairs={prefix+name for name in COMPARAISONS for prefix in ('sans-','avec-')}
    if not pairs.issubset({item['nom'] for item in rows}):raise ValueError('Incomplete comparison')
    comparaisons(rows)
    data=[{k:x[k] for k in ('nom','titre','legende')} for x in rows if x['nom']!='icone' and x['nom'] not in pairs]
    assert tpl.count('/*GALERIE*/[]')==1 and data[0]['nom']=='titre'
    data_json=json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
    ecrire(DIST/'Guide.html',tpl.replace('/*GALERIE*/[]',data_json))
    copier(SRC/'INSTALLATION.txt',DIST/'INSTALLATION.txt')
    for f in OUTILS:copier(SRC/f,DIST/'Outils'/f)
    print(len(rows),'images et guide local prêts')

def rapports():
    copier(SRC/'config/Packs.txt',DIST/'Outils/Catalogue-HD.txt')
    for name in FICHES:
        folder=WORK/'analyses' if name in ('extraction','mobiclip','icones') else PROOF
        f=folder/(name+'.json')
        value=lecture(f)
        if not value or re.search(r'[a-zA-Z]:[\\/]|\\Users\\|\.3ds\b|\\AppData\\',f.read_text('utf8'),re.I):
            raise ValueError('Relire '+name)
        copier(f,DOC/f.name)
    copier(SRC/'RAPPORT.md',DOC/'RAPPORT.md')
    from playback import main as rendu
    rendu()
    print(len(FICHES),'relevés et rapport installés')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--guide',action='store_true',help='Guide seul')
    p.add_argument('--rapports',action='store_true',help='Rapports seuls')
    a=p.parse_args()
    if a.guide or not a.rapports:guide()
    if a.rapports or not a.guide:rapports()
