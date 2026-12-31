"""Check for direct reopening in the last language, with five packages available offline."""
from pathlib import Path
import argparse, csv, json, os, re, shutil, subprocess
from deliver import ROOT,WORK,DIST,PROOF,digest,ecrire
from validation import require,lecture
from cartridges import CODES,ED,SPLIT
from catalog import noms
from check_europe import visuel
from language_roles import couples

# Page layout references. GPU transfers are controlled with
# physical identifier of each edition, including zeros in mind.
CHARGEMENT='261a5e3085c3fd91'
TITRE=('f5b229d306ef6d3f','a4192282b385104f')
JOURNAL=('9f2840c242dda948','4ef6fb45c63d0428','633dd585fc2987bf')
CREATION='36de8ba0a39c1b3a'
REQUIS=(CHARGEMENT,*TITRE,*JOURNAL)

def planches():
    refs=set(REQUIS)|{CREATION}
    tables={}
    for lg in CODES:
        tables[lg]={ref['gpu']:r['gpu'] for _,r,ref in couples(lg) if ref['gpu'] in refs}
        require(set(tables[lg])==refs and len(set(tables[lg].values()))==len(refs),lg+' planches de démarrage')
    for cle in (CHARGEMENT,TITRE[0],*JOURNAL,CREATION):
        require(len({tables[lg][cle] for lg in CODES})==5,'Langue indéterminée '+cle)
    return tables

def transferts(journal,atlas,lg,premier,logs):
    with (journal/'transferts.tsv').open(encoding='ascii') as f:
        lus={f"{int(r[2],16):016x}" for r in csv.reader(f,delimiter='\t') if r[:2]==['image','Traduction.yhd']}
    # win/007 is the notification of initialization. The game jumps it
    # when its d-header file already exists for this edition.
    require(('interface: notification ' in logs)==premier,lg+' notification de création du journal')
    obligatoires=REQUIS+((CREATION,) if premier else ())
    attendus={atlas[lg][ref] for ref in obligatoires}
    require(lus==attendus,lg+' planches manquantes '+str(attendus-lus)+' ou étrangères '+str(lus-attendus))
    for nom,roles in [('titre',TITRE),('choix',JOURNAL)]:
        with (journal/(nom+'.tsv')).open(encoding='ascii') as f:
            dessinees={f"{int(r['hash'],16):016x}" for r in csv.DictReader(f,delimiter='\t')}
        for role in roles:
            require(role in dessinees or atlas[lg][role] in dessinees,lg+' rôle '+role+' absent de '+nom)
    return {role:atlas[lg][role] for role in obligatoires}
from test_folders import LOCAL
SRC=ROOT/'Reconstruction'

def version(candidat=None):
    """Control either installation or an isolated version already launched. The final report compares the two executables again to delivery. """
    from deliver import BUILD,details
    from validation import dossier,lancement
    build=lecture(PROOF/'liaison.json')['build']
    source=DIST
    if candidat:
        source=dossier(candidat)/'Vérification locale/YoKaiWatch3'
        require((source/'essai.local').is_file() and not source.is_symlink() and not source.is_junction(),
                'La version candidate doit faire partie des essais')
        for f in ('Configurer.exe','YoKaiWatch3.exe'):
            info=details(BUILD/f)
            require(info['gui'] and info['x64'] and info['importe']==build[f.lower()]['importe'],f+' dépendances')
            build[f.lower()]=info
        lancement(candidat,build)
    require(len(build)==15 and all(digest(source/n)==d['sha256'] for n,d in build.items()),
            'Écart sur les exécutables ou leurs bibliothèques')
    return source,build

def etat(d):
    return {f.relative_to(d).as_posix():(f.stat().st_ino,f.stat().st_size,f.stat().st_mtime_ns)
            for f in d.rglob('*') if f.is_file()}

def preparer(t,app,env,build,editions,source):
    t.mkdir()
    hd=app/'HD'
    (hd/'Commun').mkdir(parents=True)
    (app/'HorsLigne').mkdir()
    (app/'essai.local').touch()
    for f in source.iterdir():
        if f.name.lower() in build:
            require(digest(f)==build[f.name.lower()]['sha256'],f.name)
            shutil.copyfile(f,app/f.name)
    base=lecture(PROOF/'separation.json')['communs']
    for n in base:(hd/'Commun'/n).hardlink_to(SPLIT/'Commun'/n)
    for lg in CODES:
        dest=hd/'Langues'/lg
        dest.mkdir(parents=True)
        for n in noms(lg):(dest/n).hardlink_to(SPLIT/'Langues'/lg/n)
    initial=etat(hd)
    require(len(initial)==57,'Fichiers des cinq éditions')
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    helper=app/'controle_bascule.exe'
    subprocess.run([csc,'/nologo','/target:exe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(helper),
                   '/r:'+str(app/'Configurer.exe'),SRC/'config/Framework.cs',SRC/'src/check_switching.cs'],check=True)
    subprocess.run([helper,editions,'preparer'],check=True,env=env,cwd=app)
    final=etat(hd)
    require(not any(final.get(n)!=info for n,info in initial.items()) and
            set(final)-set(initial)=={'Langues/'+lg+'/'+s for lg in CODES for s in ('installe.txt','controle.lock')},
            'Aucun fichier HD ne doit être recopié')
    ecrire(t/'cache.json',json.dumps(dict(etat=final,controle=digest(helper))))

def essai(t,app,env,build,lg,numero,atlas,editions):
    cache=lecture(t/'cache.json')
    helper=app/'controle_bascule.exe'
    require(digest(helper)==cache['controle'] and all(digest(app/f)==build[f.lower()]['sha256']
            for f in ('Configurer.exe','YoKaiWatch3.exe')),'Même programme et même panneau pendant toute la série')
    require(cache['etat']==json.loads(json.dumps(etat(app/'HD'))),'Cache modifié avant le choix')
    profile=app/'Donnees'
    entete=profile/'games'/('%016x'%ED[lg][1])/'save/head.yw'
    premier=not entete.exists()
    voisins={code:etat(profile/'games'/('%016x'%ED[code][1])) for code in CODES if code!=lg}
    journal=t/(str(numero)+lg)
    journal.mkdir()
    subprocess.run([helper,editions,lg],check=True,env=env,cwd=app)
    (journal/'cmd').write_text('wait 550\nhold a 12\nwait 530\nuntil titre 640\nshot titre\nwait 25\nhold a 12\nuntil journal 512\nwait 117\nshot choix\nwait 52\nquit\n','ascii')
    with (journal/'jeu.log').open('xb') as log:
        proc=subprocess.Popen([app/'YoKaiWatch3.exe'],cwd=app,creationflags=subprocess.CREATE_NO_WINDOW,
             env=dict(env,YW2_CONTROL=str(journal)),stdin=subprocess.DEVNULL,stdout=log,stderr=log)
        try:
            rc=proc.wait(timeout=140)
        except subprocess.TimeoutExpired:
            (profile/'fin').touch()
            try:proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait()
            raise
    logs=(journal/'jeu.log').read_text('utf8',errors='replace')
    prod,ident,console=ED[lg]
    require(rc==0 and 'delai depasse' not in logs and 'liaison: fonctions=38741 positions=3969939 ecarts=0' in logs and
            'edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in logs and
            re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',logs)==[(lg,'32','5')],
            lg+' chemin direct de l’exécutable')
    images={'titre':visuel(journal,'titre'),'journal':visuel(journal,'choix')}
    for nom,mode in [('titre','titre'),('choix','journal')]:
        require((journal/(nom+'.zones')).read_text('utf8').splitlines()[0]==mode,lg+' écran '+nom)
    trace=profile/'chargement.tsv'
    shutil.copyfile(trace,journal/'transferts.tsv')
    lus=transferts(journal,atlas,lg,premier,logs)
    require(entete.is_file() and entete.stat().st_size>0 and
            all(etat(profile/'games'/('%016x'%ED[k][1]))==v for k,v in voisins.items()),
            lg+' sauvegardes distinctes')
    require(cache['etat']==json.loads(json.dumps(etat(app/'HD'))) and not any((app/'HorsLigne').iterdir()),
            'Écriture ou transfert non demandé')
    facts=dict(code=lg,produit=prod,retour=rc,images=images,textures_locales=len(lus),programme_sans_argument=True,
               repertoire_source_vide=True,cache_inchange=True,premier_lancement=premier,
               sauvegardes_voisines_inchangees=True,planches=lus)
    ecrire(journal/'resultat.json',json.dumps(facts,indent=2))
    print(lg,'titre et journal, textures locales',len(lus),flush=True)
    return facts

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nom')
    p.add_argument('--editions',type=Path,default=ROOT,help='Dossier des cinq cartouches personnelles')
    p.add_argument('--preparer',action='store_true')
    p.add_argument('--candidat',help='Essai du lanceur validé avec les deux exécutables de work')
    p.add_argument('--serie',default='',help='Préfixe de la série pour vérifier le même cache avec de nouveaux journaux')
    p.add_argument('--ordre',nargs='+',choices=CODES,default=['fr','de','it','es','en','fr'])
    args=p.parse_args()
    require(re.fullmatch(r'[A-Za-z0-9_-]+',args.nom),args.nom)
    require(re.fullmatch(r'[A-Za-z0-9_-]*',args.serie),'Préfixe de série incorrect')
    editions=args.editions.resolve(strict=True)
    t=LOCAL/args.nom
    require(not t.is_junction() and not t.is_symlink() and t.resolve().parent==LOCAL.resolve(),str(t))
    app=t/'Vérification locale'/'YoKaiWatch3'
    donnees=app/'Donnees'
    source,build=version(args.candidat)
    env={k:v for k,v in os.environ.items() if not k.startswith(('YW2_','YKW3_'))}
    env.update(YKW3_TEST_DATA=str(donnees),YW2_FPS='1',YW2_DUMP_HD='1',YKW3_TEXTURE_TRACE='1')
    if args.preparer:
        preparer(t,app,env,build,editions,source)
    else:
        require(set(args.ordre)==set(CODES) and args.ordre[0]==args.ordre[-1],'Boucle sur les cinq éditions requise')
        atlas=planches()
        result=[essai(t,app,env,build,lg,args.serie+str(i),atlas,editions) for i,lg in enumerate(args.ordre)]
        for img in ('titre','journal'):
            require(len({next(a['images'][img] for a in result if a['code']==lg) for lg in CODES})==5,
                    'Captures localisées différentes '+img)
        ecrire(PROOF/'bascule.json',json.dumps(dict(binaire=build['yokaiwatch3.exe']['sha256'],
            configurateur=build['configurer.exe']['sha256'],passages=result),indent=2))
