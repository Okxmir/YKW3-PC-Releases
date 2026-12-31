"""End-to-end audits of the five editions and on-demand transfers."""
import argparse,csv,json,re
from pathlib import Path
from PIL import Image
from cartridges import CODES,ED,SOMMES,carte,SPLIT
from addons import catalog
from f10_report import audit
from validation import dossier,lecture,trial,lancement,require,interface_hd
from functools import lru_cache
from deliver import ROOT,WORK,PROOF,DIST,digest,ecrire
from language_roles import couples
import check_movies as film

def visuel(t,nom):
    p=t/(nom+'.png')
    with Image.open(p) as im:
        require(im.size==(1920,1080) and max(im.convert('L').getextrema())>75,'Capture absente ou noire '+str(p))
        im.load()
    return digest(p)

def verifier_ouverture(t,lg,variantes):
    orig=film.ANALYSIS
    try:
        film.ANALYSIS=WORK/'analyses'
        logo=[k[0] for k in film.keys('yw3_evlg_0000',240)]
        film.ANALYSIS=carte(lg)/'analyses'
        chanson=[k[0] for k in film.keys('yw3_evop_0103_'+lg,240)]
        liens={tuple(k[:3]):tuple(k[3:]) for k in lecture(film.ANALYSIS/'positions.json')}
    finally:
        film.ANALYSIS=orig
    rows=[tuple(map(int,l.split())) for l in (t/'profil/cinema.tsv').read_text('ascii').splitlines()]
    require(len(logo)==260 and len(chanson)==7320 and len(rows)==len(logo)+len(chanson),lg+' durée du film')
    confirms=0
    for i,(r,key) in enumerate(zip(rows,logo+chanson,strict=True)):
        physical=r[5:8]
        idx=i if i<len(logo) else i-len(logo)
        require(len(r)==11 and r[:3]==(i+1,0,1) and r[4]==idx and r[8:]==key,f'{lg} plan {i} hors séquence')
        if r[3]==0:
            require(physical==key,f'{lg} signature exacte {i}')
        else:
            require(r[3]==2 and liens.get(physical)==key,f'{lg} variante inconnue {i}')
            confirms+=1
    require(confirms==variantes,lg+' variantes du décodeur')
    return dict(logo=len(logo),images=len(chanson),correspondances=len(rows),variantes=confirms,absentes=0)

@lru_cache(maxsize=5)
def correspondances(lg):
    variants={}
    for _,v,ref in couples(lg):
        variants.setdefault(ref['gpu'],set()).add(v['gpu'])
    return variants

def interface(nom,lg,etape,binaire,atlas,variantes):
    t=dossier(nom)
    m=trial(nom)
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    prod,ident,console=ED[lg]
    hd=m['remaster']
    require(m['sha256_executable']==binaire and m['code_retour']==0 and not m['anomalies'],nom+' exécutable ou commandes '+str(m['anomalies']))
    require('edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in log and
            'liaison: fonctions=38741 positions=3969939 ecarts=0' in log,nom+' édition native')
    require(re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',log)==[(lg,'32','5')],nom+' mélange de packs')
    require(not any(hd[k] for k in ('voisins','absents','erreurs')) and hd['textures']>0 and hd['transferts_films']>0,nom+' lecture HD')
    require('journal' in m['ecrans'] or etape=='ouverture',nom+' journal')
    data=dict(essai=nom,edition=lg,code_retour=m['code_retour'],rendu=hd,planches={},ecrans=m['ecrans'])
    if etape=='ouverture':
        data['cinema']=verifier_ouverture(t,lg,variantes)
        require(hd['surfaces_yuv']==7580 and hd['signatures_confirmees']==variantes,nom+' flux vidéo')
        images=['debut','milieu','fin','titre']
        refs=[]
    else:
        audio=m['son']
        require(audio and audio['canaux']==2 and audio['hz']==32728 and audio['secondes_non_muettes']>20,nom+' mix stéréo')
        data['son']=audio
        if etape=='depart':
            require(m['ecrans']['meal']>=4 and m['ecrans']['dialogue']>=2 and m['ecrans']['clavier']>=2,nom+' première partie')
            images=['titre','menu','confirmer','meal','score','famille2']
            refs=['548ba','9f284','36de8']
        else:
            require(etape=='pad' and m['ecrans']['applications']>=8,nom+' Pad')
            images=['carnet','inventaire','quetes','aide','outils']
            refs=['ad16f','9f284','36de8']
        data['rendu_interface']=interface_hd(t,'meal' if etape=='depart' else 'applications',log,lg,correspondances(lg))
    lus=set(re.findall(r'lettrage: image=([0-9a-f]{16}) zones=[1-9]\d*',log))
    for role in refs:
        cle=atlas[lg][role]
        require(cle in lus and not any(atlas[k][role] in lus for k in CODES if k!=lg),nom+' langue des images '+role)
        data['planches'][role]=cle
    releve,_,_=audit(nom,catalog(SPLIT,lg))
    require(releve['transferts']['Traduction.yhd']>0 and not releve['a_verifier']
            and releve['rgb8_hors_catalogue']==releve['transferts_video_confirmes']
            and all('_0103_' not in cle or '_0103_'+lg+'.' in cle for cle in releve['films']),nom+' ressources de la langue')
    data['lectures']=releve
    data['captures']={n:visuel(t,n) for n in images}
    return data

def planches():
    # Internal name correspondence in each language archive. These four
    # sheets are distinct until in the pixels of the five editions.
    roles=('548ba','9f284','ad16f','36de8')
    tables={}
    for lg in CODES:
        tables[lg]={e['gpu'][:5]:p['gpu'] for _,p,e in couples(lg) if e['gpu'].startswith(roles)}
        require(set(tables[lg])==set(roles),'Table de planches '+lg)
    for k in roles:require(len({tables[lg][k] for lg in CODES})==5,'Référence non spécifique '+k)
    return tables

def epreuves(panneau,selection,boutons,build,separation):
    essai=dossier(selection)
    require(digest(essai/'Configurer.exe')==build['configurer.exe']['sha256'],'Binaire de transfert')
    journal=(dossier(panneau)/'controle.txt').read_text('utf-8-sig')
    require('Éditions enregistrées puis relues 5' in journal,'Enregistrement des éditions')
    with (essai/'preuve.tsv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    require([r['langue'] for r in rows]==list(CODES),'Éditions installées')
    facts={}
    for i,r in enumerate(rows):
        lg=r['langue']
        code,ident,_=ED[lg]
        require('Sélection %s %s %016x '%(lg,code,ident) in journal,'Choix du panneau '+lg)
        require(r['controle_initial']=='OK' and int(r['conserves'])==i and r['fichiers']=='5','Sélection du dossier '+lg)
        if i==0:require(r['reprise']=='oui' and int(r['partiel'])>0,'Reprise interrompue')
        require(not list((essai/'HD/Langues'/lg).glob('*.part')),'Fichier encore incomplet '+lg)
        facts[lg]=dict(produit=code,octets=separation['complements'][lg]['octets'],
                       fichiers=5,reprise_apres_octets=int(r['partiel']),packs_precedents_intacts=i)
    essais={}
    for lg,nom in boutons.items():
        d=lancement(nom,build)
        require(d['edition']==lg and d['produit']==ED[lg][0] and d['langues_presentes']==[lg] and
                d['fichiers_langue']==5 and d['octets_complement']==facts[lg]['octets'],nom+' installation sélective')
        require(d['pack_installe_au_clic']==(lg=='fr') and d['controle_sha256_complement']==(lg=='fr'),nom+' phase du transfert')
        t=dossier(nom)
        # Each run has a new directory. Date the beginning of each capture,
        # without counting the final file check as game launch time.
        start=(t/'jeu.log').stat().st_birthtime_ns
        def depuis(p):return round((p.stat().st_birthtime_ns-start)/1e9,2)
        title=depuis(t/'titre.png')
        book=depuis(t/'choix.png')
        require(0<title<book<=d['secondes']+0.25,nom+' chronologie de démarrage')
        moments=d['chronologie_s']=dict(titre=title,journal=book)
        if d['pack_installe_au_clic']:
            pack=depuis(t/'Vérification locale/YoKaiWatch3/HD/Langues'/lg/'installe.txt')
            require(0<pack<title,nom+' date du reçu')
            moments['pack']=pack
        essais[lg]=d
    return dict(panneau=panneau,essai_depot=selection,selection=facts,lancements=essais)

def telechargements(anglais,suffixe,faits):
    catalogue={}
    for ligne in (ROOT/'Reconstruction/config/Packs.txt').read_text('ascii').splitlines():
        if ligne.startswith('#') or not ligne.strip():continue
        lg,nom,taille,sha=ligne.split('\t')
        catalogue.setdefault(lg,{})[nom]=(int(taille),sha)
    require(set(catalogue)==set(CODES),'Langues du catalogue')
    groupes={}
    for code in CODES:
        t=dossier(anglais if code=='en' else code+suffixe)
        fiche=lecture(t/'https.json')
        source=catalogue[code]
        pack=t/'HD/Langues'/code
        require(fiche['origine']=='HTTPS sur 127.0.0.1' and fiche['configurateur']==faits['configurateur']==digest(t/'Configurer.exe') and
                fiche['langue']==code and fiche['requetes_autres_langues']==0 and fiche['fichiers_verifies']==len(source)==5 and
                fiche['octets']==faits['selection'][code]['octets']==sum(n for n,sha in source.values()),code+' source HTTPS')
        point=fiche['reprise']
        require(0<point<source['Traduction.yhd'][0] and int((t/'reprise.txt').read_text('ascii'))==point,code+' reprise HTTPS')
        sequence=[['Traduction.yhd',0,200],['Traduction.yhd',point,206]]
        sequence.extend([nom,0,200] for nom in source if nom!='Traduction.yhd')
        require(fiche['requetes']==sequence and set(pack.parent.iterdir())=={pack} and
                set(p.name for p in pack.iterdir())==set(source)|{'installe.txt','controle.lock'} and
                all((pack/nom).stat().st_nlink==1 and (pack/nom).stat().st_size==d[0] for nom,d in source.items()),
                code+' requêtes et contenu sélectifs')
        groupes[code]=fiche
    return groupes

def verifier(opts):
    lecture_preuve=lambda n:lecture(PROOF/(n+'.json'))
    lien=lecture_preuve('liaison')
    build=lien['build']
    jeu=build['yokaiwatch3.exe']['sha256']
    require(lien['editions']['communes']==38738 and lien['editions']['total']==38741 and
            len(lien['editions']['fonctions'])==3 and set(lien['editions']['langues'])==set(CODES),'Binaire commun')
    for f in ('Configurer.exe','YoKaiWatch3.exe'):require(digest(DIST/f)==build[f.lower()]['sha256'],'Installation '+f)
    sep=lecture_preuve('separation')
    ed=lecture_preuve('editions')
    gpu=lecture_preuve('lecteur-eu')
    ouvertures=lecture_preuve('ouvertures')
    dessin=lecture_preuve('retouches-eu')
    require(not sep['edition_dans_la_base'] and len(sep['communs'])==32 and gpu['textures_communes']==sep['textures']==26122,'Socle')
    require(gpu['toutes_les_entrees_lues'] and gpu['entrees_verifiees']==sep['textures']+sum(x['specifiques'] for x in ed.values()),'Couverture du lecteur')
    faits=epreuves(opts.panneau,opts.selection,dict(en=opts.anglais,fr=opts.francais),build,sep)
    faits.update(binaire=jeu,configurateur=build['configurer.exe']['sha256'],essais={},textures=gpu['entrees_verifiees'])
    accueil=dossier(opts.accueil)
    require(digest(accueil/'Configurer.exe')==faits['configurateur'] and not (accueil/'HD/Langues').exists() and
            'Cinq sélections, aucun transfert avant validation.' in (accueil/'controle.log').read_text('utf-8-sig'),
            'Sélection indépendante du transfert')
    etats={}
    for etat in ('debut','fr-seul',*CODES):
        f=accueil/(etat+'.png')
        with Image.open(f) as im:
            require(im.size==(1040,620),'Fenêtre du premier lancement')
            im.verify()
        etats[etat]=digest(f)
    require(len(set(etats.values()))==7,'États du premier lancement')
    faits['accueil']=dict(captures=etats,transferts_avant_validation=0)
    if opts.https:
        faits['https_par_langue']=telechargements(opts.https,opts.autres_https,faits)
        faits['https']=faits['https_par_langue']['en']
    atlas=planches()
    premieres={code:code+'Neuf'+opts.suffixe for code in CODES[1:]}
    premieres['it']='itDebut'+opts.suffixe
    for pair in opts.depart:
        code,n=pair.split('=',1)
        require(code in premieres,'Édition de départ '+code)
        premieres[code]=n
    for lg in CODES:
        print(lg,flush=True)
        s,render,patch=ed[lg],gpu['editions'][lg],dessin[lg]
        require(s['sha256']==SOMMES[lg] and (s['produit'],int(s['id'],16),s['langue_systeme'])==ED[lg],'Cartouche '+lg)
        require(s['dialogues']=='yw_lg_'+lg+'.fa' and s['sons']=='yw_sound_'+lg+'.bcsar' and
                s['scenes']['fichiers']==2845 and s['pistes_marquees']==3029,lg+' ressources')
        require(not render['ecarts_decodage'] and not render['ecarts_retour_vulkan'] and
                render['sources']==s['images']==sep['complements'][lg]['total_textures'] and
                render['sha256_retouche']==patch['sha256'] and not patch['ecarts_hors_zone'] and render['zones']==patch['zones'],lg+' post-traitement')
        if lg=='en':continue # The same English executable is tested by validation.py and movies_game.py.
        case=faits['essais'][lg]={}
        for step,nom in [('depart',premieres[lg]),('pad',lg+'Pad'+opts.suffixe),('ouverture',lg+'Chanson'+opts.suffixe)]:
            case[step]=interface(nom,lg,step,jeu,atlas,ouvertures[lg]['variantes'])
    for step in ('depart','pad','ouverture'):
        for img in faits['essais']['fr'][step]['captures']:
            if img in ('titre','menu','confirmer','meal','score','famille2','aide','inventaire','quetes','carnet'):
                require(len({x[step]['captures'][img] for x in faits['essais'].values()})==4,'Même rendu en plusieurs langues '+img)
    ecrire(PROOF/'europe.json',json.dumps(faits,ensure_ascii=False,indent=2))
    print('5 editions, 4 localized routes in addition to the English campaign. Transfers and HD plans conform.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--selection',default='selection163')
    p.add_argument('--accueil',default='accueil163')
    p.add_argument('--panneau',default='controle163')
    p.add_argument('--anglais',default='accent163')
    p.add_argument('--francais',default='frClic163')
    p.add_argument('--suffixe',default='163')
    p.add_argument('--depart',action='append',default=[])
    p.add_argument('--https',default='enTls163',help='Dossier de la vérification HTTPS locale')
    p.add_argument('--autres-https',default='Tls163',help='Suffixe des contrôles HTTPS français, italien, espagnol et allemand')
    verifier(p.parse_args())
