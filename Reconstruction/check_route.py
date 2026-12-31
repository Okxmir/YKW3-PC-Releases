"""Additional courses in French and direct click on a dialogue without touch panel."""
import argparse, csv, json, re
from collections import Counter
import numpy as np
from PIL import Image
from cartridges import ED,SPLIT
from validation import require,dossier,lecture,trial,images,interface_hd,lecture_sur_image
from check_europe import correspondances,visuel
from f10_report import audit
from addons import catalog
from deliver import PROOF,ecrire

FICHES={
    'plan': ('frPlan163',{'carte':'carte','grande':'carte','retour':'carte','bulle':'carte','suite':'exploration'}),
    'news': ('frAnnonces163',{'nouvellesA':'reponses','nouvellesB':'reponses','alternate':'reponses','nouvellesH':'reponses',
                                    'suite':'dialogue','livre':'jeu','texte':'jeu'}),
    'medallium': ('frMedaille163',{'premier':'medallium','ami':'recherche_medallium','bio2':'recherche_medallium',
                        'modele':'observation','zoom':'observation','tourne':'observation','bilan':'recherche_medallium'}),
    'battle-start': ('frMatch163',{'boutons':'combat','selection':'choix_combat','pouvoir':'charge','pivot':'charge',
                                    'chargeX':'charge','final':'victoire','bilan':'recompenses'}),
    'faces': ('frExpressions163',{'actions2':'dialogue','actions4':'dialogue','retrait':'dialogue','retour':'dialogue'}),
    'clic': ('clicRoue163',{'profFin':'jeu'})
}

def ecart(t,un,deux,boite):
    def cadre(n):
        with Image.open(t/(n+'.png')) as im:
            return np.array(im.crop(boite).convert('RGB')).astype('int16')
    return round(float(np.abs(cadre(un)-cadre(deux)).mean()),3)

def verifier(k,nom,binaire):
    t=dossier(nom)
    m=trial(nom)
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    lg='en' if k=='clic' else 'fr'
    prod,ident,console=ED[lg]
    hd=m['remaster']
    require(m['sha256_executable']==binaire and m['code_retour']==0 and not m['anomalies'],nom+' session')
    require('edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in log and
            'liaison: fonctions=38741 positions=3969939 ecarts=0' in log and
            re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',log)==[(lg,'32','5')],nom+' version')
    require(hd['textures']>0 and not any(hd[a] for a in ('erreurs','absents','voisins')),nom+' ressources HD')
    trace,_,_=audit(nom,catalog(SPLIT,lg))
    require(trace['transferts']['Traduction.yhd']>0 and not trace['a_verifier']
            and trace['rgb8_hors_catalogue']==trace['transferts_video_confirmes'] and
            all('_0103_' not in cle or '_0103_'+lg+'.' in cle for cle in trace['films']),nom+' lecture HD')
    etats,zones,roles=images(t)
    attendus=FICHES[k][1]
    require(all(etats.get(n)==mode for n,mode in attendus.items()),nom+' écrans '+str({n:etats.get(n) for n in attendus}))
    captures={n:visuel(t,n) for n in attendus}
    clics=re.findall(r'clic: (\d+,\d+) -> (\d+,\d+) / (\d+)',log)
    commandes=re.findall(r'^click[ \t]+(\d+)[ \t]+(\d+)[ \t]+\d+[ \t]*$',(t/'cmd').read_text('ascii'),re.M)
    require(len(clics)>0 and [c[0] for c in clics]==[x+','+y for x,y in commandes],nom+' ordre des clics')
    controles={}
    if k in ('news','battle-start','faces'):
        controles=interface_hd(t,k,log,lg,correspondances(lg))
    elif k=='plan':
        for name in ('carte','grande','retour','bulle'):
            commandes={s.split()[0] for s in (t/(name+'.zones')).read_text('utf8').splitlines()[1:]}
            require(commandes>={'quartier','lieu','zoom','bulle','carte','retour'},nom+' commandes du plan')
        controles={s:ecart(t,'carte',s,(60,340,665,748)) for s in ('grande','retour')}
        require(controles['grande']>14 and controles['retour']<6,nom+' zoom du quartier')
    elif k=='medallium':
        controles={a+'_'+b:ecart(t,a,b,(64,142,944,876)) for a,b in
                   (('ami','bio2'),('modele','zoom'),('zoom','tourne'))}
        require(min(controles.values())>0.5,nom+' changements de fiche ou du modèle '+str(controles))
    elif k=='clic':
        controles=lecture_sur_image(t,'profFin','428655edbbafc66b')
        require([c[0] for c in clics[-2:]]==['12,13','414,224'] and all(c[2]=='1' for c in clics[-2:]),nom+' clic de lecture')
        for s in ['suivant','dernier']:captures[s]=visuel(t,s)
        require(len(set(captures.values()))==3,nom+' progression du dialogue')
    return dict(essai=nom,edition=lg,images=len(etats),commandes_souris=len(clics),zones=zones,
                ecrans=Counter(etats.values()),captures=captures,lecture=trace,rendu=hd,controle=controles)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--essai',action='append',default=[],help='Remplacer une session, par exemple plan=frPlan02')
    args=p.parse_args()
    noms={k:r[0] for k,r in FICHES.items()}
    for v in args.essai:
        k,nom=v.split('=',1)
        require(k in noms,k)
        noms[k]=nom
    jeu=lecture(PROOF/'liaison.json')['build']['yokaiwatch3.exe']['sha256']
    result={}
    for k,n in noms.items():
        result[k]=verifier(k,n,jeu)
        print(k,n,result[k]['images'],'captures,',result[k]['zones'],'zones.',flush=True)
    ecrire(PROOF/'parcours.json',json.dumps(dict(executable=jeu,essais=result),ensure_ascii=False,indent=2))
