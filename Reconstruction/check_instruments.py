"""Measure the dial and the three shortcuts in native outputs 1080p. The rays are estimated by cover over 360 directions from the center. A edge gap measures the RGB transition in one pixel, without inferring details that the original images do not contain. Newspapers, clicks and returns to the field are checked separately for each edition."""
import argparse,csv,json,re
from cartridges import CODES,ED
from validation import images,trial,lecture
from deliver import digest,ecrire,PROOF
from instruments import MOTS
from PIL import Image
import numpy as np
from validation import dossier,require
centres=[[(1296,823),(1524,823),(1774,815),(1758,164)],[(1363,834),(1568,834),(1778,828),(1779,143)]]
def mesures(pic,now=True):
    resultat=[]
    for j,(cx,cy) in enumerate(centres[now]):
        phi=np.arange(360)*np.pi/180.
        rayons=np.arange(1,122)[:,None]
        # Read the color in circular coordinates independently of glyphs.
        arc=pic[(cy+rayons*np.sin(phi)).round().astype(int),(cx+rayons*np.cos(phi)).round().astype(int)].astype('int16')
        r,g,b=arc.transpose(2,0,1)
        if j==0: mask=(r>180)&(g>52)&(g<220)&(r-b>90)&(r-g>30)&(g-b>18)
        if j==1: mask=(r>131)&(g<139)&(r-g>65)&(b>72)&(b-g>36)
        if j==2: mask=(r>60)&(g<154)&(b>105)&(b-g>45)&(b>r+21)
        if j==3: mask=(g>105)&(b>139)&(b-r>=18)&(g-r>=12)&(abs(g-b)<44)
        t=mask.mean(axis=1)
        idx=np.where(t>.45)[0]
        if len(idx):
            resultat.append((int(2*(idx[-1]+1)),round(float(t.max()),2),int(2*np.argmax(t))))
        else:resultat.append(None)
    return resultat
def lire(nom,s='debut'):
    with Image.open(dossier(nom)/(s+'.png')) as im:return np.array(im.convert('RGB'))
def contours(pic,now=True):
    out=[]
    for j,(cx,cy) in enumerate(centres[now]):
        if j==3:
            x,y,r,h=(cx-4,cy-5,82,72) if now else (cx-4,cy-5,96,81)
        else:
            x,y=cx,cy+(21 if now else 25)
            r,h=(62,19) if now else (74,22)
        p=pic[y-h:y+h,x-r:x+r].astype('int16')
        d=np.concatenate([np.max(np.abs(np.diff(p,axis=k)),axis=-1).ravel() for k in (0,1)])
        out.append(int(np.percentile(d[d>=35],90)))
    return out

ROLES=['radar','recherche','yo_kai_pad','cadran']
CLICS=[('304,184','185,217','0')]*2+[('349,185','241,218','0'),('395,181','292,212','1024')]

def dimensions(t):
    box={}
    for line in (t/'debut.zones').read_text('utf8').splitlines()[1:]:
        nom,*nums=line.split()
        if nom in ROLES:box[nom]=list(map(float,nums))
    require(set(box)==set(ROLES[:3]),'Raccourcis absents')
    return box

def verifier(lg,binaire,suffixe,ancien,art):
    nom=lg+'Hud'+suffixe
    t=dossier(nom)
    origine=('ville' if lg=='en' else lg+'Ville')+ancien
    avant=dossier(origine)
    m=trial(nom)
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    require(m['sha256_executable']==binaire and m['code_retour']==0 and not m['anomalies'],nom+' session')
    prod,ident,console=ED[lg]
    require('edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in log and
            re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',log)==[(lg,'32','5')],nom+' monolingue')
    require(m['remaster']['textures'] and not any(m['remaster'][k] for k in ('absents','erreurs','voisins')),nom+' ressources')
    titre=art[lg]['instruments']
    require(titre['libelles']==list(MOTS[lg][:2]),nom+' version du texte')
    ids={c['nom']:c['texture'] for c in titre['cellules']}
    from navigation import PLAN
    checks={ids['montre']:1,ids['radar']:1,ids['recherche']:5+len(PLAN)}
    charges=dict((h,int(q)) for h,q in re.findall(r'lettrage: image=([0-9a-f]{16}) zones=(\d+)',log))
    require(all(charges.get(h)==q for h,q in checks.items()),nom+' retouches absentes')
    exclus={c['texture'] for autre in CODES if autre!=lg for c in art[autre]['instruments']['cellules'] if c['nom']=='recherche'}
    require(not set(charges)&exclus,nom+' mauvaise langue du bouton')
    with (t/'profil/chargement.tsv').open(encoding='ascii') as f:
        lus={f"{int(r[2],16):016x}" for r in csv.reader(f,delimiter='\t') if r[:2]==['image','Traduction.yhd']}
    require(ids['recherche'] in lus and not lus&exclus,nom+' données étrangères')
    etats,zones,_=images(t)
    for name in ('debut','montre','retour','normal','fin'):
        require(etats[name]=='exploration',nom+' retour '+name)
    require(etats['recherche']=='loupe' and etats['pad']=='applications_equipe',nom+' panneau de recherche et applications')
    clics=re.findall(r'clic: (\d+,\d+) -> (\d+,\d+) / (\d+)',log)
    require(clics==CLICS,nom+' traduction des coordonnées')
    old,new=dimensions(avant),dimensions(t)
    for role in ROLES[:3]:
        a,b=old[role],new[role]
        require(a[:4]==b[:4] and a[6:]==b[6:],nom+' cibles du stylet '+role)
    require(all(new[l][4]+new[l][6]<new[r][4] for l,r in zip(ROLES[:2],ROLES[1:3])),nom+' chevauchement')
    debut=lire(nom)
    initial=lire(origine)
    montre=lire(nom,'montre')
    retour=lire(nom,'retour')
    def transition(a,b,x,y):
        return round(float(np.abs(a[y-46:y+46,x-46:x+46].astype('int16')-b[y-46:y+46,x-46:x+46]).mean()),2)
    ecarts=[transition(debut,montre,x,y) for x,y in (centres[1][0],centres[1][3])]
    require(min(ecarts)>20 and transition(debut,retour,*centres[1][0])<4,nom+' bascule des deux cadrans')
    da,db=mesures(initial,False),mesures(debut)
    ca,cb=contours(initial,False),contours(debut)
    mesures_reelles={}
    for j,k in enumerate(ROLES):
        diametre,confiance,_=db[j]
        d=da[j][0]
        require(.80<diametre/d<.91 and confiance>.68,nom+' diamètre '+k)
        require(cb[j]>ca[j]*1.2,nom+' transition colorée '+k)
        mesures_reelles[k]=dict(diametre_avant_px=d,diametre_apres_px=diametre,
            ecart_rvb_avant=ca[j],ecart_rvb_apres=cb[j],hitbox=new[k][4:8] if k in new else None)
    traces={s:digest(t/(s+'.png')) for s in ('debut','montre','retour','recherche','pad','fin')}
    return dict(essai=nom,avant=origine,libelle=MOTS[lg][0],textures=checks,captures=traces,actions=clics,
                ecarts_bascule=ecarts,mesures=mesures_reelles,zones=zones,
                comparatif_avant=digest(avant/'debut.png'),empreinte_avant=trial(origine)['sha256_executable'])

def collecter(suffixe,ancien,binaire):
    art=lecture(PROOF/'retouches-eu.json')
    result={}
    for lg in CODES:
        result[lg]=verifier(lg,binaire,suffixe,ancien,art)
        print(lg,result[lg]['libelle'],[v['diametre_apres_px'] for v in result[lg]['mesures'].values()],flush=True)
    require(len({i['empreinte_avant'] for i in result.values()})==1,'Version de référence')
    return dict(executable=binaire,sortie=[1920,1080],facteur_geometrique=.85,
                methode='Diamètre coloré mesuré sur 360 rayons, couverture > 45 %. Écart RVB au 90e centile sur les transitions de 35 niveaux ou plus.',
                editions=result)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--suffixe',default='163')
    p.add_argument('--reference',default='150')
    a=p.parse_args()
    ident=lecture(PROOF/'liaison.json')['build']['yokaiwatch3.exe']['sha256']
    ecrire(PROOF/'instruments.json',json.dumps(collecter(a.suffixe,a.reference,ident),ensure_ascii=False,indent=2))
