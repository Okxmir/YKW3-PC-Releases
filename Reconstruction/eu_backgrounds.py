"""Text printed in the images. Dialogues remain fully read by the game."""
from eu_labels import *
import techniques as tc
import victory as vc
import teammates as eq
from currencies import jeton
from pictograms import W
from functools import lru_cache

# The order follows the original atlas cells of the edition.
def famille(*valeurs):
    d=dict(zip(('fr','de','it','es'),(v.split('|') for v in valeurs),strict=True))
    if len(set(len(v) for v in d.values()))!=1:raise ValueError(d)
    return d

VILLES=famille(
    'Pistachsburg|Ourcival|San Fantastico|Ourcival|Électropolis|Vallée du rodéo|New Yorkai|New Yorkai',
    "St. Peanutsburg|Petzlingen|Stadenstett|Petzlingen|Nordeck|Hopper's Gorge|New Yo-kai City|New Yo-kai City",
    'Arachidia|Harrilandia|San Fantastico|Harrilandia|Scintillia|Gola Balzellante|New Yo-kai City|New Yo-kai City',
    'St. Peanutsburg|Vellón|San Fantástico|Vellón|Electrópolis|Garganta Salterius|New Yo-kai City|New Yo-kai City')
MENTIONS=famille(
    'GAGNÉ !|Niveau sup. !|TERMINÉ !|Félicitations !|En attente des autres joueurs...|Musique|Menu',
    'GEWONNEN!|Levelaufstieg!|VOLLSTÄNDIG!|Glückwunsch!|Warten, bis andere Spieler übersprungen haben...|Musik|Menü',
    'HAI VINTO!|Livello +1!|COMPLETATO!|Complimenti!|In attesa degli altri per saltare...|Musica|Menu',
    '¡VICTORIA!|¡Sube de nivel!|¡COMPLETADA!|¡Enhorabuena!|Esperando a que entren otros jugadores...|Música|Menú')
COMBAT=famille(
    'Âmultime|Objets|Purifier|Cible|Annuler|Quitter|Commencer le combat|Préparation|Prends ton/stylet !',
    'Ultiseel|Items|Reinigen|Ziel|Abbrechen|Zurück|Kampfbeginn|Vorbereitung|Schnapp dir deinen/Touchpen!',
    'Energimax|Oggetti|Purifica|Bersaglio|Annulla|Esci|Inizia battaglia|Preparazione|Impugna/lo stilo!',
    'Animáximum|Objetos|Purificar|Objetivo|Salir|Atrás|Empezar combate|Preparación|¡Saca el/lápiz!')
GESTES=famille(
    'Éclate-les !|Décolle !|Coupe !|Tourne !|Frotte !|Niveau|Purifié !|Méga chance !|EXP obtenue|Relie !|Touche !|Aligne !|Tourne !|CHARGÉ !|Arrête !',
    'Zerplatzen!|Abziehen!|Durchtrennen!|Drehen!|Wischen!|Level|Gereinigt!|Glückspilz!|ERF gewonnen|Verbinden!|Antippen!|Verbinden!|Drehen!|AUFGELADEN!|Stoppen!',
    'Rompi!|Stacca!|Taglia!|Gira!|Strofina!|Liv.|Purificato!|Superfortuna!|ESP acquisita|Connetti!|Colpisci!|Abbina!|Gira!|CARICATO!|Ferma!',
    '¡Explota!|¡Quita!|¡Corta!|¡Gira!|¡Frota!|Nivel|¡Purificado!|¡Megasuerte!|EXP obtenida|¡Conecta!|¡Explota!|¡Consigue 3!|¡Gira!|¡CARGADO!|¡Para!')
EFFETS=famille(
    'Envoûté|Envoûté|Combo !|Flâne...|En garde|Raté !|Annulée!|Joli !|Sur un ami|Sur un ennemi',
    'Beseelt|Beseelt|Kombi!|Trödelt...|Blockt|Daneben!|Gestoppt!|Toll!|Für Freund|Für Gegner',
    'Incantato|Incantato|Combo!|Pigro...|Guardia|Mancato!|Annulla!|Grande!|Su un amico|Su un nemico',
    'Espiritado|Espiritado|¡Combo!|Vagueando...|En guardia|¡Fallo!|¡Anulado!|¡Genial!|En amigo|En rival')
EQUIPE=famille(
    'AMIS Yo-kai|RANG YO-KAI WATCH|Niv.|PV|EXP.|Équip.|RÉSULTATS|RÉCOMPENSE|PV|FOR.|ESP.|DÉF.|VIT.',
    'Yo-kai-Freunde|Watch-Rang|Lv.|LP|ERF|Ausrüstung|ERGEBNISSE|BELOHNUNG|LP|STK|GST|ABW|TMP',
    'Yo-kai amici|Rango Watch|Liv.|PS|ESP|Equip.|RISULTATI|RICOMPENSA|PS|FOR|SPIR|DIF|VEL',
    'Amigos Yo-kai|Rango YO-KAI WATCH|Niv.|PV|EXP|En uso|Resultado|Recompensa|PV|FUE|ESP|DEF|VEL')
BILAN=famille(
    "POINTS D'EXPÉRIENCE|ARGENT|OBJETS|Bonus Purification !|Bonus lueur !|Bonus !|Que vas-tu/choisir ?|Roue bonus !",
    'ERF|GELD|ITEM|Reinigungsbonus!|Irrlicht-Bonus!|Bonus!|Welches wirst/du wählen?|Radbonus!',
    'ESP|SOLDI|OGGETTI|Bonus Purificazione|Bonus Energiglobo!|Bonus!|Quale vuoi/scegliere?|Bonus ruota!',
    'EXP|DINERO|OBJETO|¡Bonificación de purificación!|¡Bonificación de espiritosfera!|OBJETOS|¿Cuál vas/a elegir?|¡Bonificación de rueda!')
def valider():
    for famille_ in (VILLES,MENTIONS,COMBAT,GESTES,EFFETS,EQUIPE,BILAN):
        for lg,t in famille_.items():
            manque=set(''.join(t))-set(' /')-set(G)
            if manque:raise ValueError((lg,t,manque))

def ink(t,s,bounds,skew=0,wave=.61):
    # Reserve room for upper-case diacritics before fitting the stroke.
    x,y,a,b=bounds
    if any(c.isupper() and len(unicodedata.normalize('NFD',c))>1 for c in s):
        y+=b*.15
        b*=.83
    return mask(t,s,(x,y,a,b),.082,skew,wave)
def largeur(s):
    return sum(G[c][0] if c!=' ' else .23 for c in s)+.092*(len(s)-1)
def ville(lg,i,w,h,original):
    name=VILLES[lg][0 if i==19 else i-30]
    t=Art(w,h,18)
    pos=np.nonzero(original[:,:,3]>120)
    a=min(max(8.,(pos[1].max()-pos[1].min()+1)/4-2.7),w-6.64)
    x=max(2.82,min(w-3.5-a,(pos[1].min()+pos[1].max()+1)*.125-.5*a))
    ht=12.48 if i==19 else 12.21
    m=ink(t,name,(x,(h-ht)*.47,a,ht),wave=.4)
    t.paint(grow(m,1.58*t.k),(66,21,18) if i==33 else (20,15,15),(.05,.12))
    t.paint(m,(241,219,185) if i==33 else (253,205,12))
    return t

@lru_cache(maxsize=1)
def affiche(lg):
    t=Art(256,128,10)
    text=MENTIONS[lg][0]
    width=211 if lg=='fr' else 227
    m=ink(t,text,(125.56-width/2,36.48,width,58.8),.15,.61)
    edge=grow(m,4.53*t.k)
    t.paint(edge,(190,0,14),(4.48,5.55))
    t.paint(edge,(238,0,15),(3.36,4.5))
    t.paint(edge,(29,19,24))
    t.paint(m,tc.brilliant(t,(255,100,14),(255,167,40),(255,248,99),37.4,94.1))
    shine=t.mask()
    shine.paste(m,(round(.68*t.k),round(1.34*t.k)))
    t.paint(ImageChops.subtract(m,shine),(255,229,135))
    leaves=Art(t.w,t.h,t.k)
    for n in range(25):
        x=(11.91*n+3.68*(n%3))%226+15
        y=(13.21*n)%32+59
        r=2.93+(n%4)*1.12
        leaves.path('M0 -1 L.3 -.35 L1 -.28 L.48 .29 L.58 .94 L0 .63 L-.65 .95 L-.54 .19 L-1 -.38 L-.27 -.34',
                    W,at=(x,y),scale=(r if n%2 else -r,r))
    t.paint(ImageChops.multiply(m,leaves.image.getchannel('A')),(255,255,170,120))
    return t

def mention(lg,i,j,w,h):
    a=MENTIONS[lg]
    if i==0:return affiche(lg)
    if i==13 and j==0:return vc.reduction(affiche(lg))
    if i==13 and j==2:return vc.termine(a[2])
    if i==10:
        title=a[j-41]
        wd=min(w-7.5,12.41*largeur(title))
        return badge(Art(w,h),[(title,(3.8,3.2,wd,12.3))],rim=1.36)
    t=Art(w,h,12)
    if i==15 and j==3:
        s=a[4]
        wd=min(w-11.,146.5 if lg in ('it','fr') else 211.7)
        m=ink(t,s,((w-wd)*.5,4.47,wd,14.87))
        t.paint(grow(m,1.51*t.k),(25,16,27),(.04,.31))
        t.paint(m,BLANC)
        return t
    text=a[1] if i==13 else a[3]
    wd=min(w-8.3,163 if lg in ('de','es') else 143)
    m=ink(t,text,((w-wd)/2,3.7,wd,h-8.41))
    t.paint(grow(m,1.87*t.k),(27,14,24),(.08,.27))
    t.paint(m,tc.brilliant(t,W,(255,255,229),(249,188,11),5,h-5))
    return t

def preparation(lg,j,w,h):
    a=COMBAT[lg]
    if j==0:return tc.boutons(a[:4])
    if j in range(1,5):
        d,e,size,rim,style=[(3.9,2.52,10.73,1.34,'back'),(3.9,2.52,10.73,1.34,'back'),
                     (6.6,6.17,25.58,2.64,'start'),(6.7,6.55,21.1,2.37,'prep')][j-1]
        return tc.label(a[j+3],w,h,(d,e,w-2*d,size),rim,style)
    if 5<=j<=7:
        x,y=((32,0),(12,20),(0,44))[j-5]
        return stylet(lg)[y*4:(y+h)*4,x*4:(x+w)*4]
@lru_cache(maxsize=1)
def stylet(lg):return tc.stylet(COMBAT[lg][8])

def geste(lg,i,j,w,h):
    a=GESTES[lg]
    if i==5:
        if j==5:return tc.label(a[5],w,h,(4.68,4.14,54.32,14.4),2.11,'level')
        if j in (9,10):
            wd=158 if j==9 else 151
            return tc.label(a[j-3],w,h,((w-wd)/2-.69,5.86,wd,26.35),2.94,'pure' if j==9 else 'lucky')
        if j==11:return tc.xp(a[8])
        if j>=5:return None
    if i==6:
        if j==4:
            rec=(8.78,8.85,197,22.64) if lg=='fr' else (8.42,6.93,198.8,24.73)
            return tc.label(a[13],w,h,rec,3.06,'charge')
        if 5<=j<=8:return tc.stop(j-5,a[14])
        if j==9:return tc.ame(COMBAT[lg][0])
    name=a[j if i==5 else 9+j]
    wd=min(107,14.3*len(name)+10)
    y=4.83 if h==38 else 5.85
    size=24.45 if h==38 else 25.96
    if 'É' in name:y+=3.26;size-=3.26
    return tc.label(name,w,h,((w-wd)*.5-.9,y,wd,size))

def effet(lg,j,w,h):
    s=EFFETS[lg][j-3]
    if j>=11:return tc.allie(j==11,s)
    colors=[((77,17,113),(201,134,208),(255,236,255)),
            ((171,112,3),(249,192,42),(255,250,169)),
            ((208,38,5),(255,166,135),W),
            ((255,204,217),(255,129,172),(214,29,89)),
            ((238,255,255),(123,228,251),(18,139,203)),
            ((145,106,210),(196,186,238),W),
            ((219,4,4),(255,116,132),(248,185,158)),
            ((255,178,4),(255,249,121),(255,180,4))][j-3]
    wd=min(w-9.78,max(w*.7,11.86*largeur(s)))
    size=13.05 if h<22 else 16.69
    return tc.effet(w,h,s,colors,((w-wd)/2,(h-size)/2-.29,wd,size),1.69,.105)

def equipe(lg,j,w,h):
    a=EQUIPE[lg]
    if j in (0,15,16):
        t=Art(w,h,12)
        wd=143.25
        m=ink(t,a[0 if j==0 else j-9],(8.67,9.43,wd,17.38),.028,.48)
        m=m.transform(t.size,Image.Transform.AFFINE,(1,0,0,.053,1,-1.59*t.k),Image.Resampling.BICUBIC)
        t.paint(grow(m,1.86*t.k),W)
        t.paint(m,CHARBON)
        return t
    if j==1:
        t=Art(w,h,12)
        wd=min(144.7,15.45*largeur(a[1]))
        m=ink(t,a[1],(152.44-wd,3.08,wd,12.58))
        t.paint(grow(m,1.16*t.k),CHARBON,(.81,1.13))
        t.paint(m,W)
        return t
    if 11<=j<=14:
        return eq.etiquette(a[j-9],w,h,W if j==11 else CHARBON,eq.BLEU if j==11 else W,
                        [(22.14,9.45),(17.16,7.44),(29.13,8.16),(34.5,8.1)][j-11],
                        [1.73,1.12,1.5,1.52][j-11])

def bilan(lg,j,w,h):
    s=BILAN[lg]
    if j==21:return None  # Unused, transparent in these editions. Keep the local image.
    if j in (22,23,24):
        text=s[j-22]
        wd=min(w-6.7,16.9*largeur(text)+9)
        t=Art(96,20,16)
        m=ink(t,text,(48.-wd*.5,1.96,wd,15.52),.142,.3)
        t.paint(m,tc.brilliant(t,W,[(145,240,255),(250,118,102),(174,255,99)][j-22],W,3,15))
        return t
    if j in (25,26,29):
        text=s[3 if j==25 else 4]
        t=Art(w,h,14)
        if j==25:
            m=ink(t,text,(21.37,3.01,w-26.49,13.43))
            plus=Art(w,h,t.k)
            plus.ink('M4.6 9.91 L15.47 9.91 M10.02 4.77 L10.02 15.18',W,1.97)
            m=ImageChops.lighter(m,plus.image.getchannel('A'))
        else:
            wd=108 if lg=='fr' else 117.6 if lg=='de' else 156.3
            x=160.32-wd if lg=='de' else (w-wd)*.48
            m=ink(t,text,(x,2.95,wd,13.6))
        t.paint(grow(m,1.42*t.k),(23,19,30),(.01,.28))
        t.paint(m,tc.brilliant(t,W,(135,237,254) if j!=29 else (255,122,103),W,2.9,15))
        return t
    if j==32:return tc.effet(w,h,s[5],(W,(165,251,43),W),(3.69,3.34,w-7.9,12.78),1.56,.023)
    if j==33:
        t=Art(64,40)
        a,b=s[6].split('/')
        m=ImageChops.lighter(ink(t,a,(5.32,4.3,53.42,12.34)),ink(t,b,(5.39,18.86,53.26,14.45)))
        t.paint(grow(m,1.72*t.k),(11,45,128),(.05,.4))
        t.paint(m,BLANC)
        return t
    if j==34:return vc.roue(s[7])
    if j==38 and lg!='it':return jeton(w,h,'€',(2.92,3.03,15.08,16.81),2)

def limites(lg,i,j,rect):
    x,y,u,v=rect
    if i==10 and j==46:u=474*4
    if i==15 and j==3:x,u=0,256*4
    if i==12:
        if j in (25,26,29):x,u=0,172*4
        if j==32:x=183*4
    return x,y,u,v

def dessiner(lg,i,j,original):
    h,w=(a//4 for a in original.shape[:2])
    if i in (0,13) or (i==15 and j>=2):d=mention(lg,i,j,w,h)
    elif i==2:d=preparation(lg,j,w,h)
    elif i==3 and j>=3:d=effet(lg,j,w,h)
    elif i==4:d=equipe(lg,j,w,h)
    elif i in (5,6):d=geste(lg,i,j,w,h)
    elif i==7 and j<9:d=food(lg,j)
    elif i==8 and 11<=j<63:d=action(ACTIONS[lg].split('|')[j-11],w,h)
    elif i==8 and j==63 and lg=='es':d=action('¿?',w,h)
    elif i==10:d=libelle_pad(lg,j) if j<46 else mention(lg,i,j,w,h)
    elif i==12:d=bilan(lg,j,w,h)
    elif i==19 or 31<=i<=37:d=ville(lg,i,w,h,original)
    elif i==22:d=vc.progression(j,EQUIPE[lg][8+j])
    else:return
    return d.result() if isinstance(d,Art) else d

SERVICE=famille('Journal|Changer de Yo-kai|Médaille','Tagebuch|Yo-kai wechseln|Medaille',
                'Diario|Scambia Yo-kai|Medaglia','Diario|Cambiar Yo-kai|Medalla')
def mots_objets(lg,medaille,pad,commandes):
    """Separate the little legends from their icon without changing their touchbox."""
    titre,option,mot=SERVICE[lg]
    def image(a):
        return Image.fromarray(np.ascontiguousarray(a))
    def ajouter(t,a,box):
        x,y,w,h=box
        t.image.alpha_composite(image(a).resize((round(w*t.k),round(h*t.k)),Image.Resampling.LANCZOS),
                                (round(x*t.k),round(y*t.k)))
    page=Art(240,30,12)
    ajouter(page,pad[16:204,912:1100],(15.86,2,26,26))
    ajouter(page,pad[14:198,1364:1548],(126.25,2,26,26))
    wt=min(62.1,14.45*largeur(titre))
    badge(page,[(titre,(77.8-wt*.5,7.53,wt,14.92)),(option,(157.27,7.74,76.91,14.62))],rim=1.47)
    cell=Art(62,52,16)
    ajouter(cell,medaille,(40.25,3.5,19,19))
    # Same icon in the five editions, sometimes covered by the end of the word.
    # Recover the edge from the opposite cheek, on the common reference board.
    head=commandes[585:685,954:1066].copy()
    y,x=np.indices((100,112));dy=y+585;dx=x+954
    part=np.clip((984-dx)/7,0,1)*np.clip((dy-602)/7,0,1)
    part=np.where(dy>642,np.minimum(part,np.clip(978-dx,0,1)),part)[:,:,None]
    head=np.rint((1-part)*head+part*head[:,::-1]).astype('u1')
    bord=np.minimum(683.-10.*np.power(np.abs(dx-1009.5)/43.,3.8)-dy,55.-np.abs(dx-1009.5))
    head[:,:,3]=np.where(dy<589,0,np.where(dy>642,np.clip(bord,0,1),1.)*head[:,:,3]).astype('u1')
    ajouter(cell,head,(37.25,30,21.5,18.75))
    badge(cell,[(mot,(2.24,7.03,34.09,12.41)),('Yo-kai',(2.98,32.96,30.68,12.37))],rim=1.47)
    return cell.result(),page.result()
