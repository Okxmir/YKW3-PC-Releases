"""Check the map and city ribbon after zooming in all five editions."""
from pathlib import Path
import argparse, csv, json, re
from PIL import Image,ImageChops,ImageStat
import numpy as np
from validation import require,dossier,lecture,trial,images,PROOF,digest
from cartridges import ED,CODES
from language_roles import couples
from deliver import ecrire

VILLE='795a8b83bcb46129'
VILLES={'en':'St. Peanutsburg','fr':'Pistachsburg','it':'Arachidia','es':'St. Peanutsburg','de':'St. Peanutsburg'}

def ruban(im):
    # The yellow fill belongs only to the lettering in the header area.
    # Measure output pixels rather than relying on the size of the source atlas.
    r,g,b=np.asarray(im.crop((0,35,800,154)).convert('RGB')).astype(np.int16).transpose(2,0,1)
    y,x=np.where((r>218)&(g>148)&(b<86)&(r>g+18)&(g>b+90))
    require(x.size>4000,'Titre de carte absent ou éteint')
    x0,y0,x1,y1=int(x.min()),35+int(y.min()),1+int(x.max()),36+int(y.max())
    require(x0>=12 and x1<=758 and y0>=38 and y1<=150 and x1-x0>220 and y1-y0>=35,
            'Titre coupé ou déplacé '+str((x0,y0,x1,y1)))
    # The dark outline extends past the gold fill. Check its actual extent too.
    v,u=np.where((r<42)&(g<42)&(b<42))
    require(u.size>4000,'Contour des lettres absent')
    cadre=[int(u.min()),35+int(v.min()),1+int(u.max()),36+int(v.max())]
    require(4<=cadre[0]<x0 and 36<=cadre[1]<y0 and x1<cadre[2]<790 and y1<cadre[3]<153,
            'Contour du titre trop près du bord '+str(cadre))
    return [x0,y0,x1,y1],int(x.size),cadre

def verifier(nom,lg,game,refs):
    t=dossier(nom)
    m=trial(nom)
    prod,ident,console=ED[lg]
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    require(m['sha256_executable']==game and m['code_retour']==0 and not m['anomalies'],nom+' session')
    require('edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in log and
            re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',log)==[(lg,'32','5')],nom+' monolingue')
    require(m['remaster']['textures'] and not any(m['remaster'][k] for k in ('absents','erreurs','voisins')),nom+' ressources')
    with (t/'profil/chargement.tsv').open(encoding='ascii') as f:
        lus={f"{int(r[2],16):016x}" for r in csv.reader(f,delimiter='\t') if r[:2]==['image','Traduction.yhd']}
    index=lus&refs[lg]
    require(len(index)==1 and not any(lus&refs[k] for k in CODES if k!=lg),nom+' version du titre')
    etats,_,_=images(t)
    require(etats['debut']==etats['suite']=='exploration' and etats['menu']=='journal',nom+' retour de carte')
    require(re.findall(r'clic: (\d+,\d+) -> (\d+,\d+) / \d+',log)==[('102,194','306,167'),('173,70','308,44')],
            nom+' touches de carte')
    traces={}
    zones={}
    for name in ('carte','grande','retour','bulle'):
        require(etats[name]=='carte',nom+' '+name)
        zones[name]={q.split()[0] for q in (t/(name+'.zones')).read_text('utf8').splitlines()[1:]}
        require(zones[name]>={'quartier','lieu','zoom','bulle','carte','retour'},nom+' commandes manquantes')
        p=t/(name+'.png')
        with Image.open(p) as im:
            require(im.size==(1920,1080),nom+' dimensions')
            boite,n,cadre=ruban(im)
            bloc=im.crop((60,340,665,748)).convert('RGB')
            if name=='carte':base=bloc
            ecart=round(float(np.mean(ImageStat.Stat(ImageChops.difference(base,bloc)).mean)),2)
            traces[name]=dict(lettres_xyxy=boite,contour_xyxy=cadre,pixels_dores=n,variation_quartier=ecart,sha256=digest(p))
    require(all(v['lettres_xyxy']==traces['carte']['lettres_xyxy'] and v['pixels_dores']==traces['carte']['pixels_dores']
                and v['contour_xyxy']==traces['carte']['contour_xyxy']
                for v in traces.values()),nom+' ruban instable')
    require(traces['grande']['variation_quartier']>14 and traces['retour']['variation_quartier']<6,
            nom+' zoom aller-retour')
    return dict(essai=nom,edition=prod,titre=VILLES[lg],planche=next(iter(index)),captures=traces)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--suffixe',default='163')
    p.add_argument('--essai',action='append',default=[],help='Remplacer une session, par exemple fr=frVille02')
    args=p.parse_args()
    ids={lg:lg+'Ville'+args.suffixe for lg in CODES}
    ids['en']='ville'+args.suffixe
    for v in args.essai:
        code,n=v.split('=',1)
        require(code in ids,code)
        ids[code]=n
    jeu=lecture(PROOF/'liaison.json')['build']['yokaiwatch3.exe']['sha256']
    refs={lg:{r['gpu']for _,r,ref in couples(lg) if ref['gpu']==VILLE} for lg in CODES}
    facts={}
    for lg,n in ids.items():
        facts[lg]=verifier(n,lg,jeu,refs)
        print(n,facts[lg]['titre'],facts[lg]['captures']['carte']['lettres_xyxy'],flush=True)
    require(len({x['planche'] for x in facts.values()})==5,'Cinq planches localisées attendues')
    ecrire(PROOF/'cartes-eu.json',json.dumps(dict(executable=jeu,editions=facts),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
