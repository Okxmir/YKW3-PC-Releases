"""Verification of the provenance of the five icons and the selection of the notice. The boards of the five editions are reread in their native definition. The pixels are compared after interpolation with each patch packed. The logbook of the recompiled game is sampled all nine images. For a given moment, only the last previous or equal measure is admissible in order not to confuse two successive selections."""
import argparse,csv,hashlib,json,re
from cartridges import CODES,ED,SPLIT
from signs import FILE,load_patch
from instruments import planches,tuiles,MONTRE
from original_notice import original,PLANCHE,ZONE,TAILLE
from local_pad import render
from cartridges import carte
import numpy as np
from language_roles import couples
from deliver import digest,ecrire,PROOF
from validation import dossier,trial,lecture,require,images

NOMS={'en':'Wanted Yo-kai','fr':'Yo-kai Wanted','it':'Yo-kai Wanted',
      'de':'Yo-Banditen','es':'Yo-delincuentes'}
def pixels(lg,root):
    f=root/'Langues'/lg/FILE
    pieces=load_patch(f)
    def verifier(h,x,y,arr):
        cle,=[c for c in pieces if c[0]==int(h,16)]
        val,=[p for sx,sy,_,p in pieces[cle] if sx==4*x and sy==4*y]
        net=val.transpose(1,0,2)
        require(net.shape==arr.shape and net.tobytes()==arr.tobytes(),lg+' région différente '+h)
        return dict(planche=h,x=x,y=y,largeur=net.shape[1],hauteur=net.shape[0],
                    rgba=hashlib.sha256(net.tobytes()).hexdigest())
    source=original(lg)
    regions=render(carte(lg),lg)
    require(len(regions)==25,lg+' icônes du Pad')
    for (x,y,w,h),payload in regions.items():
        arr=np.frombuffer(payload,np.uint8).reshape(w,h,4).transpose(1,0,2)
        verifier(PLANCHE,x//4,y//4,arr)
    affiche=np.frombuffer(regions[(224,448,224,224)],np.uint8).reshape(224,224,4).transpose(1,0,2)
    poster=dict(planche=PLANCHE,nom='data/menu/mm_top_d00_'+lg+'.xa/002.xi',
                region=ZONE,source=source.size,cible=TAILLE,filtre='Pad x4, contours et contraste local',
                original_rgba=hashlib.sha256(source.tobytes()).hexdigest(),
                agrandi_rgba=hashlib.sha256(affiche.tobytes()).hexdigest())
    compare=verifier(PLANCHE,56,112,affiche)
    require(poster['agrandi_rgba']==compare['rgba'],lg+' affichage')
    autres={nom:verifier(planches(lg)[c][0],x,y,part) for c,x,y,nom,part in tuiles(lg)}
    require(len(autres)==7 and len(MONTRE)==24,lg+' variantes incomplètes')
    return dict(panneau=poster,commandes=autres,composants_cadran=len(MONTRE),pack=digest(f))

def rendu(lg,nom,binaire):
    t=dossier(nom)
    m=trial(nom)
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    prod,ident,console=ED[lg]
    require(m['sha256_executable']==binaire and m['code_retour']==0 and not m['anomalies'],nom+' session')
    require('edition: %s %s id=%016x console=%d'%(lg,prod,ident,console) in log,nom+' copie')
    require(re.findall(r'packs: edition=(\w+) commun=(\d+) locale=(\d+)',log)==[(lg,'32','5')],nom+' langue')
    require(m['remaster']['textures'] and not any(m['remaster'][k] for k in ('absents','erreurs','voisins')),nom+' ressources')
    require('lettrage: image='+PLANCHE+' zones=25' in log,nom+' icônes absentes')
    require('clic: 362,42 -> 310,30 / 256' in log,nom+' page 2')
    etats=images(t)[0]
    titre,={r['gpu'] for n,r,e in couples(lg) if e['gpu']=='ad16fb92dbf73ab0'}
    require('lettrage: image='+titre+' zones=' in log,nom+' titres absents')
    journal={}
    with (t/'profil/cellules.tsv').open(encoding='ascii') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if r['lcd']!='320' or r['hash'] not in (PLANCHE,titre):continue
            val=tuple(float(r[k]) for k in ('x','y','w','h','u','v','a','b'))
            journal.setdefault(int(r['frame']),set()).add((r['hash'],val))
    vues={}
    for s,v in [('avis',32),('spots',128),('retour',32)]:
        require(etats[s]=='applications_equipe',nom+' Pad '+s)
        with (t/(s+'.tsv')).open(encoding='ascii') as f:
            lectures=list(csv.DictReader(f,delimiter='\t'))
        frame=int(lectures[0]['frame'])
        instant=max(k for k in journal if k<=frame)
        require(frame-instant<=9,nom+' échantillon '+s)
        require((PLANCHE,(20,42,56,56,56,112,56,56)) in journal[instant],nom+' cellule '+s)
        require((titre,(16,76,64,32,256,v,64,32)) in journal[instant],nom+' libellé '+s)
        require(all(any(r['hash']==ref and r['screen']=='1' and float(r['x0'])==x and float(r['y0'])==y
                        for r in lectures) for ref,x,y in [(PLANCHE,20,42),(titre,16,76)]),nom+' capture '+s)
        vues[s]=dict(image=frame,mesure=instant,surligne=v==32,sha256=digest(t/(s+'.png')))
    return dict(essai=nom,nom=NOMS[lg],planche_libelle=titre,controles=vues)

def collecter(suffixe,binaire,root=SPLIT):
    editions={}
    retouches=lecture(PROOF/'retouches-eu.json')
    for lg in CODES:
        visuels=pixels(lg,root)
        require(visuels['pack']==retouches[lg]['sha256'],lg+' empreinte du pack')
        jeu=rendu(lg,lg+'Avis'+suffixe,binaire)
        editions[lg]=dict(**visuels,**jeu)
        print(lg,jeu['nom'],len(visuels['commandes'])+1,'régions et 3 vues conformes',flush=True)
    require(len({i['panneau']['original_rgba'] for i in editions.values()})==1,'Affiche de départ')
    require(len({i['panneau']['agrandi_rgba'] for i in editions.values()})==1,'Affiche à l’arrivée')
    return dict(executable=binaire,sortie=[1920,1080],editions=editions,
        methode='Lecture des pixels RGBA depuis la cellule originale de chaque langue, comparaison octet par octet après agrandissement et décompression. Le titre du Pad reste séparé.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--suffixe',default='163')
    a=p.parse_args()
    ident=lecture(PROOF/'liaison.json')['build']['yokaiwatch3.exe']['sha256']
    ecrire(PROOF/'avis.json',json.dumps(collecter(a.suffixe,ident),ensure_ascii=False,indent=2))
