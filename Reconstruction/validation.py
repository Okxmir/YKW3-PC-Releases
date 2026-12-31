"""Cross-checking of play trials, launcher, backups and rendering."""
from collections import Counter
import argparse, csv, json, math, re, statistics
from pathlib import Path
from PIL import Image, ImageStat
from deliver import WORK,PROOF,DIST,digest,ecrire
from package_build import lecture,SRC
from measurements import trial,stats
from trial import find_rom

from test_folders import emplacement
GAME='00040000001d6800'
REFERENCE='a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994'

def require(cond,why):
    if not cond: raise ValueError(why)

def dossier(name):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',name):raise ValueError(name)
    return emplacement(name)

def empreintes(root):
    return {p.relative_to(root).as_posix():digest(p) for p in root.rglob('*') if p.is_file()}

def sauvegarde(t,params):
    source=params['reprendre']
    if not source: return {}
    origin=empreintes(dossier(source)/'profil/games'/GAME)
    before=list((t/'profil/sauvegardes').glob(GAME+'-*'))
    require(params['securite'] and len(before)==1, f'{t.name} sauvegarde au démarrage')
    require(origin and 'save/game1.yw' in origin and origin==empreintes(before[0]),t.name+' copie de secours')
    after=empreintes(t/'profil/games'/GAME)
    changed=after.get('save/game1.yw','')!=origin['save/game1.yw']
    require(after and len(after)>=len(origin), t.name+' partie test')
    return dict(copie_integrale=True,fichiers=len(origin),progression_modifiee=changed)

def images(t):
    screens={}
    targets=0
    events=Counter()
    for path in t.glob('*.zones'):
        lines=path.read_text('utf8').splitlines()
        screens[path.stem]=lines[0]
        for line in lines[1:]:
            role,*v,flags=line.split()
            ox,oy,sw,sh,x,y,w,h=map(float,v)
            for a,b,c,d,ww,hh in [(ox,oy,sw,sh,320,240),(x,y,w,h,428,240)]:
                require(all(math.isfinite(z) for z in (a,b,c,d)) and min(a,b)>=-.07 and
                        min(c,d)>0 and a+c<=ww+.07 and b+d<=hh+.07,f'{path.name} {role} {line}')
            targets+=1
            events[role]+=1
        with Image.open(path.with_suffix('.png')) as im:
            require(im.size==(1920,1080) and im.format=='PNG',path)
            im.load()
    return screens,targets,events

def lecture_sur_image(t,nom,style):
    # For an entirely blank lower LCD, the panel compositor must not run.
    # Require the no-panel branch, one full-frame confirm target, the real
    # top speech bubble + glyphs + arrow, and their presence in the output.
    zones=(t/(nom+'.zones')).read_text('utf8').splitlines()
    require(zones==['jeu','lire 0 0 320 240 0 0 428 240 1'],t.name+' touche de lecture en plein écran '+nom)
    with (t/(nom+'.tsv')).open('rt',encoding='ascii') as f:
        layers=list(csv.DictReader(f,delimiter='\t'))
    bottom=[q for q in layers if q['screen']=='1']
    top=[q for q in layers if q['screen']=='0' and q['depth']=='0']
    def boite(q):
        return tuple(float(q[k]) for k in ('x0','y0','x1','y1'))
    ui='36de8ba0a39c1b3a'
    require(len(bottom)==1 and bottom[0]['hash']==ui and bottom[0]['vertices']=='6' and
            boite(bottom[0])==(0,0,320,240),t.name+' calque inférieur vide '+nom)
    require(any(q['hash']==style and q['vertices']=='72' and 8<boite(q)[0]<11 and
                417<boite(q)[2]<421 and boite(q)[1::2]==(168,233) for q in top),t.name+' style de la bulle '+nom)
    require(any(q['hash']==ui and boite(q)==(0,146,428,240) for q in top),t.name+' cadre de la bulle '+nom)
    mots=[q for q in top if q['hash']=='7f8bcf8614a9db55' and int(q['vertices'])>=120 and
          50<=boite(q)[0]<65 and 175<boite(q)[1]<200 and boite(q)[3]<226]
    arrows=[q for q in top if q['hash']==ui and q['vertices']=='6' and boite(q)[0]==380 and
            boite(q)[2]==404 and 199<=boite(q)[1]<=211 and boite(q)[3]-boite(q)[1]==24]
    require(len(mots)==len(arrows)==1,t.name+' lettres et flèche '+nom)
    def rect(q):
        x,y,u,v=boite(q)
        return (round(x*1920/428),round(y*4.5),round(u*1920/428),round(v*4.5))
    import numpy as np
    with Image.open(t/(nom+'.png')) as im:
        light=np.asarray(im.convert('L'))
        tx=np.asarray(im.crop(rect(mots[0])).convert('L'))
        r,g,b=np.asarray(im.crop(rect(arrows[0])).convert('RGB')).astype(np.int16).transpose(2,0,1)
    red=int(np.count_nonzero((r>165)&(r>g+50)&(r>b+25)))
    ink=int(np.count_nonzero(tx<95))
    white=int(np.count_nonzero(tx>175))
    require(red>640 and ink>=2200 and white>tx.size*.45 and
           max(light[800:980].mean(axis=1))>165 and min(light[815:975].mean(axis=1))>115,
           t.name+' flèche, encre ou fond du dialogue masqués '+nom)
    return dict(capture=nom,cellule_du_haut=style,pixels_encre=ink,pixels_marqueur=red,
                ecran_inferieur_vide=True,touche_lecture=[0,0,428,240],bouton='A')

def plan_du_parc(t):
    # The moving target and player sit on the right. The streets and
    # coastline to the left are stationary during these four views.
    region=(54,342,476,747)
    origins=[]
    tiles=[]
    for name in ['carte','carteB','carteC','carteD']:
        records=(t/(name+'.zones')).read_text('utf8').splitlines()
        bounds=next(line.split()[1:5] for line in records if line.startswith('quartier '))
        origins.append(tuple(map(float,bounds)))
        with Image.open(t/(name+'.png')) as im:
            tiles.append(im.convert('RGB').crop(region).tobytes())
    require(len(set(origins))==1 and origins[0][0]>19,t.name+' décalage permanent du plan')
    require(len(set(tiles))==1 and len(tiles[0])==170910*3,t.name+' stabilité de la carte')
    # The glowing quest pin must land completely inside the panned
    # area, including at the largest extent of its ring.
    counts=0
    for name in ['plan','carte','carteB','carteC','carteD','retour','stable','stableB']:
        with (t/(name+'.tsv')).open('rt',encoding='utf8') as f:
            marks=[r for r in csv.DictReader(f,delimiter='\t') if r['screen']=='1']
        flag=next(r for r in marks if r['hash']=='5d55b5e5044734e3')
        lines=(t/(name+'.zones')).read_text('utf8').splitlines()
        area=next(row.split()[1:5] for row in lines if row.startswith(('plan ','quartier ')))
        x,y,w,h=map(float,area)
        require(float(flag['x0'])>x and float(flag['y0'])>y and float(flag['x1'])<x+w and
                float(flag['y1'])<y+h,t.name+' destination masquée sur '+name)
        counts+=1
    return dict(plans_compares=len(tiles),pixels_fixes=len(tiles[0])//3,
                fenetre_du_quartier=origins[0],epingles_entieres=counts)

def plan_du_port(t,log):
    # Test the actual SDL input path at five points uncovering the *old*
    # 3DS soft-key bounds. The last click is the relocated Pad button.
    clicks=[row for row in log.splitlines() if row.startswith('entreePC:') and 'souris=1 ' in row]
    require(len(clicks)==5 and all(row.endswith(' -> 0 pad=0,0 ecran=0 0,0') for row in clicks),
            t.name+' boutons masqués sous la carte')
    crops={}
    count=0
    margin=320
    # In manual close-up the game replaces the distant objective by a
    # directional arrow. All other views should contain the three pins.
    for name in 'plan coin pres route carte carteB carteC carteD est ouest eloigne retour stable stableB eloigneB eloigneC'.split():
        rows=(t/(name+'.zones')).read_text('utf8').splitlines()
        x,y,w,h=crops[name]=tuple(map(float,next(row.split()[1:5] for row in rows if row.startswith(('plan ','quartier ')))))
        with (t/(name+'.tsv')).open('rt',encoding='utf8') as f:
            marks=[r for r in csv.DictReader(f,delimiter='\t') if r['screen']=='1']
        flags=[r for r in marks if r['hash']=='5d55b5e5044734e3' or
               (r['hash']=='a73afb9e2c782c0d' and r['vertices']=='6')]
        require(len(flags)==3 and sum(r['hash']=='5d55b5e5044734e3' for r in flags)==1,t.name+' repères de '+name)
        for flag in flags:
            pad=min(float(flag['x0'])-x,float(flag['y0'])-y,x+w-float(flag['x1']),y+h-float(flag['y1']))
            require(pad>=2,t.name+' repère rogné sur '+name)
            margin=min(pad,margin)
            count+=1
    for series in ['plan coin pres route','carte carteB carteC carteD est ouest','retour stable stableB','eloigneB eloigneC']:
        require(len({crops[k] for k in series.split()})==1,t.name+' cadrage instable '+series)
    require(crops['plan'][2]>250 and crops['retour'][2]>240,t.name+' cadrage du port')
    return dict(plans_compares=len(crops),reperes_entiers=count,marge_minimale=round(margin,2),
                contacts_isoles=len(clicks),avant=crops['plan'],apres=crops['retour'])

def choix_des_plats(t):
    # The game's highlight is drawn vertically on the source display, but
    # the two food illustrations and the clickable areas sit side by side.
    evidence={}
    for name,right in [('attMenu',False),('droite',True),('gauche',False),('stickD',True),('stickG',False)]:
        with (t/(name+'.tsv')).open('rt',encoding='utf8') as f:
            marks=[r for r in csv.DictReader(f,delimiter='\t') if r['screen']=='1']
        orange=[float(r['y0']) for r in marks if r['hash']=='bd7d5af9df9c9369']
        white=[float(r['y0']) for r in marks if r['hash']=='064c29f164d7f675']
        require(orange==[115 if right else 72] and white==[72 if right else 115],t.name+' choix '+name)
        zones={r.split()[0]:list(map(float,r.split()[1:9])) for r in (t/(name+'.zones')).read_text('utf8').splitlines()[1:]}
        ax,ay,aw,ah=zones['sushi'][4:]
        bx,by,bw,bh=zones['tempura'][4:]
        require(ax+aw<=bx and by<=48<=by+bh and bx<=265<=bx+bw,t.name+' couverts '+name)
        evidence[name]='tempura' if right else 'sushi'
    return evidence

def suivi_des_quetes(t):
    # Both the next-action button and the *current* objective should
    # change colour in opposite directions, and revert on the second click.
    evidence={}
    for name,quest in [('trace',True),('histoire',False),('priorite',True),('pret',True)]:
        lines=(t/(name+'.zones')).read_text('utf8').splitlines()
        x,y,w,h=next(tuple(map(float,row.split()[5:9])) for row in lines if row.startswith('objectif '))
        require(x<=148 and 149<=x+w and y<=127<=y+h,t.name+' changement de mission '+name)
        with Image.open(t/(name+'.png')) as im:
            crop=im.convert('RGB')
            def signal(rect):
                r,g,b=ImageStat.Stat(crop.crop(rect)).mean
                return round(r-b,2)
            button=signal((625,530,718,618))
            current=signal((4,975,90,1075))
        polarity=1 if quest else -1
        require(button*polarity>48 and current*polarity< -48,t.name+' objectif actif '+name)
        evidence[name]=dict(quete=quest,commande_rouge_moins_bleu=button,bandeau_rouge_moins_bleu=current)
    return evidence

def centre_viseur(t,name,loupe=False):
    key='a7c312601791f9b2' if loupe else 'c9cf23302b59d8ba'
    with (t/(name+'.tsv')).open('r',encoding='utf8') as f:
        coords=[]
        for r in csv.DictReader(f,delimiter='\t'):
            if r['screen']!='0' or r['hash']!=key or r['vertices']!='42':continue
            u,v,x,y=[float(r[k]) for k in ('x0','y0','x1','y1')]
            if 44<=x-u<=72 and abs(x-u-y+v)<.8:
                coords.append((round((u+x)/2,2),round((v+y)/2,2),round(x-u,2)))
    require(len(coords)==1,t.name+' mire non unique '+name+' '+str(coords))
    return coords[0]

def precision(t):
    # All comparisons are against the game-drawn reticle after a real
    # mouse click or a swipe. Work in the 428 x 240 HUD coordinate space.
    goals=[(1364*428/1920,594/4.5),(123,143),(289,68),(92,44),
           (1525*428/1920,860/4.5),(214,120),(316,66),(64,148),(299,166),
           (959*428/1920,541/4.5)]
    points=[]
    for i,(u,v) in enumerate(goals,1):
        x,y,_=centre_viseur(t,'delta'+str(i),True)
        d=math.hypot(u-x,v-y)
        require(d<4,t.name+' déplacement '+str((i,x,y,u,v,d)))
        err=math.hypot((u-x)*1920/428,(v-y)*1080/240)
        points.append(dict(voulu=[round(u,2),round(v,2)],lu=[x,y],erreur=round(d,3),
                           ecart_1080p_px=round(err,3)))
    return dict(espace=[428,240],points=points,erreur_max=max(o['erreur'] for o in points),
                max_1080p_px=max(o['ecart_1080p_px'] for o in points))

def ciblage(t,log):
    # Check that the pointer is actually hitting the active one of two
    # contexts. Red lock, pin placed, reopen, remove, automatic return.
    watch=centre_viseur(t,'viseBal',True)
    require(abs(watch[0]-214)<3 and abs(watch[1]-46)<4 and watch[2]>60,t.name+' détection')
    names='viser stick stickRetour glisse tir repriseTir'.split()
    points={n:centre_viseur(t,n) for n in names}
    require(points['viser']==(214,120,62) and points['stick'][0]<173 and points['stick'][2]==52 and
            abs(points['stickRetour'][0]-214)<=20,t.name+' stick')
    require(math.hypot(points['glisse'][0]-148,points['glisse'][1]-165)<4 and points['glisse'][2]==52,
            t.name+' déplacement de la mire')
    require(math.hypot(points['tir'][0]-214,points['tir'][1]-120)<4 and points['tir'][2]==62,t.name+' verrouillage')
    green=[]
    for name in ('viser','repriseTir'):
        buttons={p.split()[0]:p.split() for p in (t/(name+'.zones')).read_text().splitlines()[1:]}
        for key,code in (('retirer',2048),('retour',2)):
            row=buttons[key]
            require(int(row[-1])==code and float(row[6])+float(row[8])<201,t.name+' hors des jauges '+key)
        with Image.open(t/(name+'.png')) as im:
            green.append(round(ImageStat.Stat(im.convert('RGB').crop((296,803,578,862))).mean[1],1))
    require(green[1]-green[0]>56 and 'clic: 94,185' in log,t.name+' épingle inactive '+str(green))
    return dict(espace=[428,240],loupe=watch,mire=points,bouton_retrait_avant_apres=green)

def bandes_parasites(t,regions=None):
    """Identify the lines of one or two rows located at the joint of two thumbnails."""
    import numpy as np
    # Compare each possible line to both sides. A real contour has a different
    # colour on either side. An atlas leak returns to the same colour immediately.
    if regions is None:regions=[('noms','titre',32,760,147), ('noms','prénom',142,658,796),
        ('noms','cartes',1001,1814,717), ('menu','journal_1',449,1455,512),
        ('menu','journal_2',569,1466,809)]
    result={}
    for file,name,x1,x2,y in regions:
        with Image.open(t/(file+'.png')) as im:
            require(im.size==(1920,1080),file+' dimensions')
            crop=np.asarray(im.crop((x1,y-3,x2,y+5)).convert('RGB')).astype(np.int16)
        high=0
        for line in range(2,5):
            for height in (1,2):
                a,b,c=crop[line-1],crop[line],crop[line+height]
                delta=np.maximum(np.minimum(b-a,b-c),np.minimum(a-b,c-b))
                visible=np.any((delta>7)&(np.abs(a-c)<7),axis=1)
                high=max(high,int(np.count_nonzero(visible)))
        result[name]=round(high/(x2-x1),4)
    return result

def verifier_fleche(t):
    """Read the marker in the catch and look for a jump between phases, regardless of the PICA anchor chosen before rendering."""
    import numpy as np
    liste=sorted(f for f in t.glob('*.png') if re.fullmatch(
        r'(?:recompense|livre\d+|vignette\d+|actions[24]|souple|nate\d+|jiba\d+|bas|stable|normal)',f.stem))
    xs=[];hauteurs=[];bords=[]
    for f in liste:
        with Image.open(f) as im:
            data=np.asarray(im.crop((1630,865,1815,1051)).convert('RGB')).astype(np.int16)
        r,g,b=data[:155].transpose(2,0,1)
        yy,xx=np.where((r>182)&(g<69)&(b<113)&(r>b+92))
        require(640<=len(xx)<=2010,t.name+' marqueur '+f.stem+' '+str(len(xx)))
        xs.append(float(xx.mean()+1630))
        hauteurs.append(int(yy.max()-yy.min()+1))
        if not f.stem.startswith(('recompense','livre','vignette')):
            counts=np.all(data[135:,69:148]>249,axis=2).sum(axis=0)
            bords.append(int(counts.min()))
            require(counts.min()>=6,t.name+' liseré coupé '+f.stem)
    require(len(bords)>=12 and len(xs)>=25,t.name+' contrôle du rebond incomplet')
    require(min(hauteurs)<=58 and max(hauteurs)>=81,t.name+' animation de flèche absente')
    require(max(abs(x-1738) for x in xs)<2,t.name+' déplacement latéral du marqueur')
    return dict(captures=len(liste),bord_min_px=min(bords),amplitude_x_px=round(max(xs)-min(xs),3),
                hauteur_encre_px=[min(hauteurs),max(hauteurs)])

def interface_hd(t,scenario,log,langue='en',variantes=None):
    """Check that the intended artwork was actually on screen and transferred."""
    import numpy as np
    applied={h:int(n) for h,n in re.findall(r'^lettrage: image=([0-9a-f]{16}) zones=(\d+)',log,re.M)}
    report={'planches_actives':{}}
    # Localized PICA records use a common layout role on some screens but
    # preserve the actual texture identifier where the layout requires none.
    # Require a matching physical upload as well as a drawn layer.
    if langue!='en':
        require(variantes is not None and 'packs: edition='+langue+' commun=32 locale=5' in log,
                t.name+' version des planches')
    def active(name,ids):
        with (t/(name+'.tsv')).open('r',encoding='utf8') as f:
            visible={row['hash'] for row in csv.DictReader(f,delimiter='\t') if int(row['vertices'])>0}
        for h in ids.split():
            candidats={h} if langue=='en' else variantes.get(h,{h})
            valides={v for v in candidats if (h in visible or v in visible) and applied.get(v,0)>0}
            require(len(valides)==1,f'{t.name} {name} planche absente ou ambiguë {h} {valides}')
            code=next(iter(valides))
            report['planches_actives'][code]=applied[code]
    def image(name):
        with Image.open(t/(name+'.png')) as im:
            return np.asarray(im.convert('RGB')).astype(np.int16)
    def zones(name,role):
        lines=(t/(name+'.zones')).read_text('utf8').splitlines()[1:]
        return [list(map(float,row.split()[5:9])) for row in lines if row.split()[0]==role]
    dialogue='36de8ba0a39c1b3a 7f8bcf8614a9db55 ea9784a49cce8039'
    if scenario=='battle-start':
        active('boutons','e0a19bcd9134d166 c9cf23302b59d8ba')
        active('pouvoir','7ebea3b3af44c633')
        active('final','3173eed7bcba6d64')
        active('bilan','6d9e9080cac72f84 433bf7ccb1795772 25ff74b4ee7f1a27')
        terrain=zones('pivot','geste')
        progress=zones('pivot','progression')
        require(len(terrain)==len(progress)==1 and terrain[0][1]+terrain[0][3]<progress[0][1],
                t.name+' geste ou jauge masqués')
        def or_vif(rgb):
            r,g,b=rgb.transpose(2,0,1)
            return int(((r>220)&(g>145)&(g<248)&(b<96)&(r>g+8)).sum())
        r,g,b=image('final')[54:568,605:1390].transpose(2,0,1)
        rouge=int(((r>=191)&(g<54)&(b<63)).sum())
        jaune=or_vif(image('final')[54:568,605:1390])
        require(rouge>5600 and jaune>36000,t.name+' lettres de victoire')
        board=image('bilan')
        montants={}
        for role in ('experience','argent'):
            (x,y,w,h),=zones('bilan',role)
            crop=board[round((y+.44*h)*4.5):round((y+h)*4.5),round((x+.48*w)*1920/428):round((x+w)*1920/428)]
            montants[role]=or_vif(crop)
            require(montants[role]>550,t.name+' chiffres absents '+role)
        report.update(pixels_victoire=[rouge,jaune],pixels_montants=montants)
    if scenario=='faces':
        report['fleche']=verifier_fleche(t)
        active('actions2',dialogue+' 428655edbbafc66b 04c17a6efd110441')
        active('actions4',dialogue+' d50622e52aa79f0b 04c17a6efd110441')
        # Two states of animation at rest. Check the size of the element
        # in the rendering list, point of contact and image displayed.
        for shot,x,y in [('retrait',268,203),('retour',264,200)]:
            active(shot,'04c17a6efd110441')
            with (t/(shot+'.tsv')).open('r',encoding='utf8') as f:
                frames=[r for r in csv.DictReader(f,delimiter='\t') if r['screen']=='1' and r['hash']=='04c17a6efd110441']
            require(len(frames)==1 and [round(float(frames[0][q])) for q in ('x0','y0','x1','y1')]==[x,y,312,237],
                    t.name+' défilement '+shot)
            (left,top,w,h),=zones(shot,'defilement')
            require(left<401<left+w and top<20<top+h,t.name+' cible de défilement')
        report['ecart_animation']=round(float(np.abs(image('retrait')[20:160,1725:1900]-image('retour')[20:160,1725:1900]).mean()),3)
        require(report['ecart_animation']>4 and 'clic: 401,20 -> 286,221 / 0' in log,t.name+' défilement inactif')
        regions=[('actions2','Nate',1506,1670,468),('actions4','Jibanyan',216,421,468),('actions4','contour_bulle',68,121,791)]
        report['raccords']=bandes_parasites(t,regions)
        require(max(report['raccords'].values())<.09,f"{t.name} trait de raccord {report['raccords']}")
    if scenario=='meal':
        fin,discussion=('stable','famille3') if langue=='en' else ('score','famille2')
        active(fin,'548ba0be357f0acd 8474488030d8ddcf')
        active(discussion,dialogue+' 428655edbbafc66b')
        report['raccords']=bandes_parasites(t,[(discussion,'Nate',244,412,468)])
        require(report['raccords']['Nate']<.09,t.name+' liseré du portrait')
        r,g,b=image(fin)[46:306,320:1600].transpose(2,0,1)
        high=int(((r>140)&(r>g+68)&(b<100)).sum())
        require(high>9000,t.name+' titre du résultat')
        report['pixels_titre']=high
    if scenario in ('applications','pad-team'):
        headers='2382b54621986309 667bd3c01d5e3a4e d6bad5a4a915510a 9f2840c242dda948 45beca816b589dd8 ad16fb92dbf73ab0 5338025df192f34e'
        active('aide',headers)
        if scenario=='pad-team':
            active('vide',headers+' 6d9e9080cac72f84')
            # Real save with 42, 49 and 18 HP. Check the fill starts on its
            # track and stays there when paging away, including the full bar.
            gauges=0
            for name in ('carnet','spots','vide','premier'):
                board=image(name)
                for x,y,n in ((220,475,50),(514,449,84),(810,470,25)):
                    r,g,b=board[y-27:y+8,x-15:x+120].transpose(2,0,1)
                    yy,xx=np.where((r>=235)&(g>120)&(b<20))
                    require(len(xx)>90 and abs(xx.min()-15)<3 and abs(xx.max()-14-n)<3 and
                            abs(yy.max()-27)<3,t.name+' décalage d’une jauge sur '+name)
                    gauges+=1
            report['jauges_verifiees']=gauges
        for name in ('carnet','aide','vide','retour','raccourci','premier'):
            apps=zones(name,'application')
            require(len(apps)==8,t.name+' nombre de cases du Pad')
            for i,(x,y,w,h) in enumerate(apps):
                require(min(w,h)>40,t.name+' dimensions des cases')
                for a,b,c,d in apps[:i]:
                    cross=min(a+c,x+w)-max(a,x),min(b+d,y+h)-max(b,y)
                    require(min(cross)<.06,t.name+' chevauchement de cases')
        report['cases_verifiees']=48
        for name,other in [('vide','raccourci'),('retour','premier')]:
            ox,oy,w,h=zones(name,'pages')[0]
            box=np.s_[round(oy*4.5):round((oy+h)*4.5),round(ox*1920/428):round((ox+w)*1920/428)]
            def compare(u,v):
                return np.mean(np.abs(image(u)[box]-image(v)[box]))
            eq=compare(name,other);change=compare(name,'retour' if name=='vide' else 'vide')
            require(change>eq+3.,f'{t.name} pagination {eq:.3f} {change:.3f}')
            report['pagination_'+name]=[round(float(z),3) for z in (eq,change)]
    if scenario=='news':
        active('nouvellesA',dialogue+' 064c29f164d7f675 bd7d5af9df9c9369')
        report['selections']=[]
        for name,selected in [('nouvellesA',0),('nouvellesB',1),('alternate',1),('nouvellesH',0)]:
            buttons=zones(name,'reponse')
            require(len(buttons)==2 and buttons[0][1]+buttons[0][3]<buttons[1][1],t.name+' deux réponses')
            frame=image(name)
            max_black=np.mean(frame[60:1000,425:1495].max(2)<16,axis=1).max()
            require(max_black<.68,t.name+' bande noire '+name)
            for i,(x,y,w,h) in enumerate(buttons):
                r,g,b=frame[round((y+.22*h)*4.5):round((y+.8*h)*4.5),
                            round((x+.1*w)*1920/428):round((x+.9*w)*1920/428)].transpose(2,0,1)
                rate=((r>b+45)&(g>95)).mean() if i==selected else (b>r+22).mean()
                require(rate>.70,t.name+' couleur de la sélection '+name)
            report['selections'].append(selected+1)
        require('clic: 170,57 -> ' in log and 'controle: sprite f51fb260345d71e7 a ' in log,t.name+' choix et récompense')
        for name in ('livre','texte'):
            active(name,'f51fb260345d71e7 aba6add3340884c1 7f8bcf8614a9db55')
            a=image(name)
            r,g,b=a[291:576,812:1104].transpose(2,0,1)
            red=int(((r>140)&(r>g+50)&(b<105)).sum())
            if langue=='fr':
                # The French notification wraps. The first line is black,
                # the second one is green with a separate black exclamation.
                r,g,b=a[922:1025,695:1176].transpose(2,0,1)
                dark=int((a[808:907,695:1216].max(axis=2)<83).sum())
                signe=int((a[922:1025,1176:1216].max(axis=2)<83).sum())
                require(dark>4700 and signe>175,t.name+' deux lignes et ponctuation '+name)
                report['ponctuation_'+name]=signe
            else:
                r,g,b=a[867:969,512:1073].transpose(2,0,1)
                dark=int((a[867:969,1076:1400].max(axis=2)<83).sum())
            green=int(((g>95)&(g>r+42)&(g>b+32)).sum())
            require(red>13000 and green>5900 and dark>2800,t.name+' Médaillium '+name)
            report['couleurs_'+name]={'livre_rouge':red,'nom_vert':green,'texte_noir':dark}
    return report

def escale(t):
    markers={}
    for name in 'steamer vague1 vague2 stable loin milieu devant toutPres'.split():
        with (t/(name+'.tsv')).open('r',encoding='utf8') as f:
            rows=list(csv.DictReader(f,delimiter='\t'))
        flags=[r for r in rows if r['hash']=='d24ac41da5e6445f' and r['screen']=='0']
        require(len(flags)==1 and {'7b14c90f04df144f','1e785e86e4bad934'}<={r['hash'] for r in rows},
                t.name+' drapeau ou débarcadère '+name)
        u,v,x,y=[float(flags[0][k]) for k in ('x0','y0','x1','y1')]
        require(166<u<x<220 and 82<v<100 and 21<x-u<30 and abs(y-v-x+u)<.3,
                t.name+' position du drapeau '+str((u,v,x,y)))
        markers[name]=[u,v,x,y]
    require(markers['loin'][1]<markers['devant'][1],t.name+' déplacement sur le quai')
    return dict(drapeaux=markers)

def controler(essai,identite):
    t=dossier(essai)
    m=trial(essai)
    params=lecture(t/'mesures.json')['params']
    scen=params.get('scenario')
    require(scen,essai+' sans scénario')
    require(not params.get('hors_temps_reel'),essai+' collecte de référence')
    log=(t/'jeu.log').read_text('utf8',errors='replace')
    require("liaison: fonctions=38741 positions=3969939 ecarts=0" in log,essai+' index des appels natifs')
    require(re.search(r'^gpu: echantillons contours=4$',log,re.M) and not params.get('sans_lissage'),
            essai+' anticrénelage 3D sur le PC de référence')
    sequence=(SRC/'scenarios'/(scen+'.cmdtxt')).read_text('ascii').strip()
    require(sequence==(t/'cmd').read_text('ascii').strip(),essai+' séquence modifiée')
    require(m['sha256_executable']==identite and m['code_retour']==0,essai+' binaire')
    require(m['configuration'] and 'linked=1 functions=38741 output=1920x1080 scale=5 dual=0 widescreen=1' in m['configuration'],essai+' affichage')
    require(bool(m['interpolation'])==params['interp'],essai+' interpolation')
    require(m['gpu'] and 'NVIDIA' in m['gpu'] and m['presentation']['echecs']==0,essai+' rendu')
    require(m['remaster']['textures'] and not m['remaster']['erreurs'] and not m['remaster']['absents'],essai+' ressources')
    require(m['jeu_fps'] and m['vblank_hz'] and m['memoire'],essai+' métriques')
    require(m['son'] and m['son']['canaux']==2 and m['son']['secondes_non_muettes']>0,essai+' son')
    require(not m['anomalies'],f"{essai} {m['anomalies'][:2]}")
    screens,targets,events=images(t)
    demand=set(re.findall(r'^shot\s+(\w+)\s*$',sequence,re.M))
    require(demand and demand<=set(screens),essai+' captures absentes '+str(demand-set(screens)))
    require(set(m['captures'])=={'1920x1080'} and m['captures']['1920x1080']==len(screens),essai+' taille')
    rules=lecture(SRC/'scenarios/expected.json')[scen]
    for key,states in rules['ecrans'].items():
        require(key in screens and screens[key] in states.split(),f"{essai} étape {key} {screens.get(key)} attendu {states}")
    for key in rules.get('actions','').split():require(key in events,essai+' commande '+key)
    # The render thread can append its timing just before an input line's
    # first character. Match the complete event and validate every input in order.
    touches=re.findall(r'^click[ \t]+(-?\d+)[ \t]+(-?\d+)[ \t]+\d+[ \t]*$',sequence,re.M)
    lus=re.findall(r'clic: (-?\d+),(-?\d+) -> -?\d+,-?\d+ / \d+',log)
    clicks=len(lus)
    require(len(touches)==sequence.count('click ') and lus==touches,
            f'{essai} clics ou ordre différents, lus {lus}, attendus {touches}')
    saved=sauvegarde(t,params)
    if rules.get('ecriture'):require(saved.get('progression_modifiee'),essai+' écriture du journal')
    row=dict(essai=essai,scenario=scen,interpolation=params['interp'],msaa=4,captures=len(screens),modes=len(set(screens.values())),
             etapes=len(rules['ecrans']),zones=targets,roles=len(events),commandes_souris=clicks,partie=saved)
    if scen=='new-game':
        row['bords_images']=bandes_parasites(t)
        require(max(row['bords_images'].values())<.18,essai+' traits de raccord '+str(row['bords_images']))
    if scen=='wheel':row['lecture_sur_image']=lecture_sur_image(t,'profFin','428655edbbafc66b')
    if scen=='lunch':row['lecture_sur_image']=lecture_sur_image(t,'posteFin','d50622e52aa79f0b')
    if scen=='park':row['position_carte']=plan_du_parc(t)
    if scen=='crossing':row['cadrage_port']=plan_du_port(t,log)
    if scen=='lunch':row['choix_des_plats']=choix_des_plats(t)
    if scen=='tracking':row['tracking']=suivi_des_quetes(t)
    if scen=='precision':row['precision']=precision(t)
    if scen=='targeting':row['targeting']=ciblage(t,log)
    if scen=='stopover':row['stopover']=escale(t)
    if scen in ('faces','meal','applications','pad-team','news','battle-start'):
        row['interface_hd']=interface_hd(t,scen,log)
    return row,m,events

def reconstruction(root,played):
    # Compare engine sources independently from files edited after the
    # clean build, including the final test report and the guide.
    ref=dossier(played)
    info=lecture(WORK/root/'rapports/liaison.json')
    require(info['fonctions_liees']==38741 and not info['manquantes'],'Reconstruction isolée')
    require(info['editions']==lecture(PROOF/'liaison.json')['editions'],'Fonctions propres aux éditions')
    manifest=lecture(WORK/root/'FABRICATION.json')['fichiers']
    for key in ('Reconstruction/cartridges.py','Reconstruction/multilingual_core.py'):
        require(key in manifest,'Outil multilingue absent '+key)
    checked=0
    for p,sh in manifest.items():
        if p.startswith('work/sources/clockwork/') or p.startswith('Reconstruction/src/') or \
           Path(p).name in ['compilation.ps1','rebuild.py','dependencies.py','mapping.py','codec.py',
                              'cartridges.py','multilingual_core.py','language_roles.py','deliver.py']:
            require(digest(SRC.parent/p)==sh and digest(WORK/root/p)==sh,'Source différente '+p)
            checked+=1
    game=info['build']['yokaiwatch3.exe']
    require(game['x64'] and digest(WORK/root/'YoKaiWatch3/YoKaiWatch3.exe')==game['sha256'],'Exécutable de contrôle')
    proof=trial(played)
    require(proof['sha256_executable']==game['sha256'] and proof['code_retour']==0,'Essai de la reconstruction')
    require(not proof['anomalies'] and proof['remaster']['textures'] and not proof['remaster']['erreurs'],'Jeu après reconstruction')
    return dict(sources_controlees=checked,fonctions_natives=info['fonctions_liees'],
                sha256=game['sha256'],code_retour=proof['code_retour'],ecrans=proof['ecrans'],
                chargements=proof['remaster']['textures'],installeur='rebuild.py')

def lancement(name,build):
    root=dossier(name)
    data=lecture(root/'preuve.json')
    require(data['code_retour']==0 and data['clic']=='Jouer' and data['format']=='1920x1080' and
            data['images']>0 and data['lectures_video']>0 and data['ecrans']==['titre','journal'],'Panneau')
    for f in ('Configurer.exe','YoKaiWatch3.exe'):
        require(digest(root/'Vérification locale/YoKaiWatch3'/f)==build[f.lower()]['sha256'],f+' différent')
    return data

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('essais',nargs='+')
    parser.add_argument('--lanceur')
    parser.add_argument('--reconstruction',nargs=2,metavar=('DOSSIER','ESSAI'))
    parser.add_argument('--sortie',type=Path)
    opt=parser.parse_args()
    build=lecture(PROOF/'liaison.json')['build']
    identity=build['yokaiwatch3.exe']['sha256']
    require(digest(DIST/'YoKaiWatch3.exe')==identity,'Liaison récente')
    require(len(set(opt.essais))==len(opt.essais),'Doublons')
    result=[]
    samples=[]
    roles=Counter()
    for name in opt.essais:
        row,m,e=controler(name,identity)
        print(name,row['scenario'],row['captures'],'captures,',row['zones'],'zones,',row['commandes_souris'],'clics')
        result.append(row)
        samples.append(m)
        roles.update(e)
    if not opt.sortie:return
    require(opt.sortie.resolve().is_relative_to(PROOF.resolve()),opt.sortie)
    require(opt.lanceur and opt.reconstruction,'Test du lanceur et reconstruction nécessaires au rapport')
    require(lecture(PROOF/'mesures.json')==json.loads(json.dumps(samples)),'Mesures différentes')
    usage=lecture(PROOF/'usage-final.json')
    observed={s['essai'] for s in usage['essais']}
    require(observed>=set(opt.essais) and all(not x['a_verifier'] for x in usage['essais']),'Vérification F10')
    current=usage['campagne']
    require(current['sha256']==identity and current['essais']==opt.essais and
            current['sources_statiques_rencontrees']>0 and current['a_verifier']==0,
            'Relevés du programme installé')
    require({x['scenario'] for x in result}>=set(lecture(SRC/'scenarios/expected.json')),'Liste de scénarios incomplète')
    proof=dict(executable=identity,lanceur=lancement(opt.lanceur,build),reconstruction=reconstruction(*opt.reconstruction),
               duree_essais_s=round(sum(x['duree'] for x in samples),2),captures=sum(x['captures'] for x in result),
               zones_bornees=sum(x['zones'] for x in result),roles=len(roles),clics=sum(x['commandes_souris'] for x in result),
               copies_de_secours=sum(bool(x['partie']) for x in result),
               ecrans=sorted({n for m in samples for n in m['ecrans']}),
               images_intermediaires=sum((m['interpolation'] or {}).get('intermediaires',0) for m in samples),
               essais_normaux=stats([y[3] for m in samples if not m['interpolation'] for y in m['intervalles_300_vblanks']]),
               memoire_privee_Mio_max=max(m['memoire']['privateMiB']['maximum'] for m in samples),
               secondes_son=round(sum(m['son']['secondes'] for m in samples),3),resultats=result)
    require(digest(find_rom())==REFERENCE,'Cartouche différente')
    proof['sha256_cartouche_inchangee']=REFERENCE
    ecrire(opt.sortie,json.dumps(proof,indent=2,ensure_ascii=False))
    print(proof['copies_de_secours'],'parties vérifiées.',proof['captures'],'images relues.')

if __name__=='__main__':main()
