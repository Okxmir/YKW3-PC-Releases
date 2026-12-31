"""Review the PNGs actually saved by F10 and install the selected complements. The inventory mode does not write anything in the game. No existing pack or file is replaced."""
import argparse, csv, json, os, re, struct, time
from pathlib import Path
from collections import Counter, defaultdict
from PIL import Image

HERE=Path(__file__).resolve().parent
PORTABLE=HERE.parent if (HERE.parent/'HD').is_dir() else HERE.parent/'YoKaiWatch3'
PATTERN=re.compile(r'([a-fA-F0-9]{16})_(\d+)x(\d+)_f(\d+)\.png')
HEAD=struct.Struct('<8sII')
ENTRY=struct.Struct('<QHHHHQII')

CODES=('en','fr','de','it','es')

def langue(data):
    chemin=data/'settings.ini'
    if not chemin.is_file():return None
    if chemin.is_symlink() or chemin.stat().st_size>1048576:raise ValueError('Unexpected profile')
    reglages={k.strip().lower():v.strip() for k,v in (l.split('=',1) for l in
              chemin.read_text('utf-8-sig').splitlines() if '=' in l and not l.startswith(('#',';')))}
    actif=reglages.get('game_path','').casefold()
    if actif:
        for i,lg in enumerate(CODES):
            ident=f'{0x40000001d6800+256*i:016x}'
            if actif==reglages.get('dump.'+ident,'').casefold():return lg
    numero=reglages.get('language','')
    return CODES[int(numero)-1] if numero in ('1','2','3','4','5') else None

def catalog(folder,code='en'):
    result={}
    if code is not None and code not in CODES:raise ValueError('Langue non prise en charge')
    if (folder/'Commun').is_dir():
        packs=sorted((folder/'Commun').glob('*.yhd'))
        if len(packs)!=14:raise ValueError('The HD/Commun folder is incomplete.')
        if code:
            local=folder/'Langues'/code/'Traduction.yhd'
            if not local.is_file():raise ValueError('Installer le pack '+code+' dans le configurateur avant le contrôle.')
            packs.append(local)
    else:
        packs=sorted(folder.glob('*.yhd'))
    for pack in packs:
        if pack.is_symlink() or not pack.resolve().is_relative_to(folder.resolve()):raise ValueError(pack)
        with pack.open('rb') as f:
            magic,count,length=HEAD.unpack(f.read(HEAD.size))
            if magic!=b'YWHDTX02' or length!=ENTRY.size or count>100000: raise ValueError(pack)
            table=f.read(count*length)
            if len(table)!=count*length:raise ValueError('Index tronqué '+pack.name)
            for h,w,t,fmt,factor,off,num,flags in ENTRY.iter_unpack(table):
                if (h,w,t,fmt) in result:raise ValueError('Entrée dupliquée '+pack.name)
                result[(h,w,t,fmt)]=(pack.stem,factor)
    return result

def analyse(dossier,known):
    ls=[]
    hashes=defaultdict(set)
    for file in sorted(dossier.glob('*.png')):
        m=PATTERN.fullmatch(file.name)
        if not m or file.is_symlink() or not file.is_file(): continue
        tag=m[1].lower()
        w,h,fmt=map(int,m.groups()[1:])
        if not 0<w<=2048 or not 0<h<=2048 or fmt>13: raise ValueError(file.name)
        key=int(tag,16),w,h,fmt
        with Image.open(file) as im:
            if im.format!='PNG' or im.size!=(w,h):raise ValueError(file.name)
            extrema=im.convert('RGBA').getextrema()
        rec=dict(fichier=file.name,identifiant=tag,largeur=w,hauteur=h,format=fmt,
                 categorie='interface',facteur=4 if max(w,h)<=512 else 2,etat='candidat')
        hashes[tag].add((w,h,fmt))
        if key==(0xd97acb5d1396d71f,8,8,1):
            # 60 black pixels and four R, V, B, white controls.
            # Interpolating the values would change the sampling of the pallet.
            rec['etat']='palette RVB de service'
        elif all(a==b for a,b in extrema) or extrema[-1][1]==0:
            rec['etat']='uni ou invisible'
        elif key in known:
            rec['categorie'],rec['facteur']=known[key]
            rec['etat']='deja couvert'
        elif fmt==1 and w==512 and h in (256,512):
            rec['etat']='video possible'
        elif fmt==0 and (w,h) in ((128,128),(256,256),(256,512),(512,512)):
            rec['etat']='cible de rendu possible'
        elif fmt in {5,6,7,8,9,10,11}:
            rec['categorie']='canaux'
        ls.append(rec)
    for k in known:
        if f'{k[0]:016x}' in hashes: hashes[f'{k[0]:016x}'].add(k[1:])
    for rec in ls:
        if len(hashes[rec['identifiant']])>1:rec['etat']='plusieurs geometries, garder les packs'
    return ls

def enhanced(src,r,net,engine,cat):
    k=r['facteur']
    kind=cat or r['categorie']
    if kind=='polices': k=4
    if engine=='cuda':
        import numpy as np
        strength={'libelles':.58,'interface':.72,'objets':.72,'decors':.83,'effets':.36}.get(kind,.87)
        if kind!='polices' and r['format'] in {5,6,7,8,9,10,11}:kind='canaux'
        # The PNG F10 is oriented for the GPU drive. The model has been used
        # in the source file marker during pack manufacturing.
        x=np.rot90(np.asarray(src),-1).copy()
        arr=net.textures([x],k,strength,kind,src.getextrema()[3][0]!=255)[0]
        return Image.fromarray(np.rot90(arr).copy())
    size=src.width*k,src.height*k
    if kind in ('polices','canaux') or r['format'] in {5,6,7,8,9,10,11}:
        return Image.merge('RGBA',[c.resize(size,Image.Resampling.BICUBIC) for c in src.split()])
    return src.resize(size,Image.Resampling.LANCZOS)

def process(a):
    jeu=a.jeu.resolve()
    data=(a.profil or jeu/'Donnees').resolve()
    src=(a.source or data/'dump/textures/yw3').resolve()
    if not src.is_dir():
        print('No F10 sessions to be considered in',src)
        return []
    dest=data/'mods/yw3/Complements/textures'
    if not dest.resolve().is_relative_to(data) or dest.resolve().is_relative_to(src):
        raise ValueError('The target folder must remain in the profile and out of extractions.')
    code=getattr(a,'langue',None) or langue(data)
    if (jeu/'HD/Commun').is_dir() and not code:
        raise ValueError('Choisis la langue dans Configurer.exe ou indique --langue en, fr, de, it ou es.')
    rows=analyse(src,catalog(jeu/'HD',code))
    selected={s.lower() for s in a.choisir}
    if selected-set(r['identifiant'] for r in rows):raise ValueError('At least one identifier is missing from the source folder.')
    net=None
    for r in rows:
        tag=r['identifiant']
        out=dest/r['fichier']
        if out.exists():
            r['installation']='present'
            continue
        if not a.installer or (selected and tag not in selected):continue
        if r['etat']!='candidat':
            if tag not in selected or not a.explicite or r['etat'].startswith(('plusieurs','uni','palette')):continue
        if a.moteur=='cuda' and net is None:
            from ai import Anime
            net=Anime()
        with Image.open(src/r['fichier']) as im:
            result=enhanced(im.convert('RGBA'),r,net,a.moteur,a.categorie)
        dest.mkdir(exist_ok=True,parents=True)
        tmp=out.with_suffix('.'+str(time.time_ns())+'.part')
        with tmp.open('xb') as f:result.save(f,format='PNG')
        with Image.open(tmp) as check:
            if check.mode!='RGBA' or check.size!=result.size or check.tobytes()!=result.tobytes():
                raise ValueError(tmp.name)
        if out.exists():raise FileExistsError(out)
        tmp.rename(out)
        r.update(installation=a.moteur,sortie=list(result.size))
    if a.rapport:
        a.rapport.parent.mkdir(parents=True,exist_ok=True)
        with a.rapport.open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2)
    print(json.dumps(dict(Counter(r['etat'] for r in rows)),ensure_ascii=False))
    for r in rows:
        if r['etat']=='candidat' or 'installation' in r:print(r['fichier'],r['categorie'],r.get('installation','en attente'))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jeu',type=Path,default=PORTABLE)
    p.add_argument('--langue',choices=CODES,help='Édition à examiner, par défaut celle du configurateur')
    p.add_argument('--profil',type=Path,help='Par défaut, Donnees à côté du jeu')
    p.add_argument('--source',type=Path,help='Par défaut, dump/textures/yw3 dans le profil')
    p.add_argument('--rapport',type=Path,help='Nom de fichier JSON inédit')
    p.add_argument('--installer',action='store_true',help='Ajouter les candidats, sans écrasement')
    p.add_argument('--choisir',nargs='+',default=[],help='Limiter aux identifiants F10 (16 chiffres hexadécimaux)')
    p.add_argument('--explicite',action='store_true',help='Autoriser aussi un identifiant déjà couvert ou dynamique indiqué par --choisir')
    p.add_argument('--moteur',choices=['cpu','cuda'],default='cpu',help='Filtrage Pillow ou Real-ESRGAN dans le dossier de fabrication')
    p.add_argument('--categorie',choices=['interface','libelles','polices','canaux','decors','art','effets'])
    process(p.parse_args())
