"""Victory cards and summary elements. The values are always composed by the original functions."""
from PIL import Image,ImageDraw,ImageChops
from functools import partial
from drawing import Art,grow,avec_marge
from stamps import mask,CHARBON,BLANC
from techniques import brilliant
from pictograms import W
from teammates import TEAM

WIN='3173eed7bcba6d64'
GAIN='433bf7ccb1795772'
BILAN='25ff74b4ee7f1a27'

def affiche():
    # Two independent lines on the same shadow.
    # stars is limited to ink to preserve counterforms.
    t=Art(256,128,10)
    haut=mask(t,'YOU',(64.3,22.37,126.26,37.46),.065,.194,.92)
    bas=mask(t,'WON!',(50.96,69.11,158.02,38.52),.068,.183,.81)
    m=ImageChops.lighter(haut,bas)
    outline=grow(m,5.08*t.k)
    t.paint(outline,(192,2,25),(5.93,6.85))
    t.paint(outline,(235,0,20),(4.43,5.1))
    t.paint(outline,(27,18,24))
    for motif,y in ((haut,22),(bas,69)):
        t.paint(motif,brilliant(t,(255,105,19),(255,169,44),(255,247,101),y,y+37))
        gleam=t.mask()
        gleam.paste(motif,(round(.68*t.k),round(1.34*t.k)))
        t.paint(ImageChops.subtract(motif,gleam),(255,225,129))
    leaves=Art(t.w,t.h,t.k)
    for i,(x,y,r) in enumerate([(81,48,8.2),(108,39,6.7),(120,53,6.9),(140,46,6.77),(149,35,5.78),
                             (167,46,9.23),(60,96,7.36),(77,92,9.18),(95,94,6.6),(110,95,7.2),
                             (129,91,9.44),(143,94,6.14),(156,86,10.06),(178,93,9.6),(197,84,7.9)]):
        leaves.path('M0 -1 L.3 -.35 L1 -.28 L.48 .29 L.58 .94 L0 .63 L-.65 .95 L-.54 .19 L-1 -.38 L-.27 -.34',
                    W,at=(x,y),scale=(r if i%2 else -r,r))
    t.paint(ImageChops.multiply(m,leaves.image.getchannel('A')),(255,255,170,102))
    return t

def reduction(t):
    small=Art(128,64,10)
    small.image.alpha_composite(t.image.resize((1080,524),Image.Resampling.LANCZOS),(93,128))
    return small

def titre(text):
    t=Art(168,32,12)
    m=mask(t,text,(9.34,8.99,99.54 if text=='RESULTS' else 112.37,18.79),.072,.021,.64)
    m=m.transform(t.size,Image.Transform.AFFINE,(1,0,0,.071,1,-1.63*t.k),Image.Resampling.BICUBIC)
    t.paint(grow(m,1.98*t.k),W)
    t.paint(m,CHARBON)
    return t

def niveau():
    t=Art(94,22)
    a=mask(t,'Level',(7.71,3.55,41.53,12.25),.082,wave=.92)
    b=mask(t,'Up!',(57.28,3.58,28.92,14.67),.097,wave=.92)
    m=ImageChops.lighter(a,b)
    t.paint(grow(m,1.93*t.k),(27,14,24),(.08,.27))
    t.paint(m,brilliant(t,W,(255,255,229),(249,188,11),5,16))
    return t

def termine(texte='COMPLETE!'):
    t=Art(112,48,12)
    m=mask(t,texte,(8.86,12.8,94.82,21.43),.075,.136,.49)
    t.paint(grow(m,2*t.k),(0,173,227),(1.17,2.1))
    t.paint(grow(m,1.86*t.k),(14,9,16))
    t.paint(m,brilliant(t,W,(255,245,73),(249,151,3),13.56,32))
    return t

def montant(i,grand):
    w,h= (28,30) if grand else (24,26)
    t=Art(w,h,16)
    a,hg=(21.1,21.78) if grand else (17.99,18.39)
    if i==1:a*=.55
    m=mask(t,str(i),((w-a)*.49,(h-1-hg)*.41,a,hg),.07,.197,.47)
    t.paint(grow(m,1.5*t.k),(43,23,22),(.47,.95))
    t.paint(grow(m,1.22*t.k),(43,23,22))
    t.paint(m,brilliant(t,(255,253,176),(255,193,23),(255,220,3),3,h-5))
    return t

def devise():
    t=Art(27,29,18)
    from applications import symbole
    m=symbole(t,(4.8,3.98,16.92,20.66),.182)
    t.paint(grow(m,1.48*t.k),(43,23,22),(.34,.41))
    t.paint(m,brilliant(t,(255,253,176),(255,193,23),(255,220,3),3,24))
    return t

def inter():
    t=Art(14,16,16)
    t.oval(1.28,2.38,10.52,10.28,t.grad(((255,247,130),(255,195,17)),3,9),(43,23,22),1.22)
    return t

def libelle(titre,fill,width):
    t=Art(96,20,16)
    m=mask(t,titre,(48.93-width*.5,1.4,width,16.39),.089,.166,.34)
    t.paint(m,brilliant(t,W,fill,W,3,15))
    return t

def ecran(job):
    poster=affiche()
    yield job(WIN,0,0,256,128,'Victoire',poster)
    yield job(GAIN,128,128,128,64,'Victoire · rappel',partial(reduction,poster))
    yield job(GAIN,152,40,94,22,'Victoire · nouveau niveau',niveau)
    yield job(GAIN,136,200,112,48,'Victoire · terminé',termine)
    for name,y in [('RESULTS',256),('REWARD',288)]:
        yield job(TEAM,80,y,168,32,'Victoire · '+name,partial(titre,name))
    for i in range(10):
        x,y=(i*28,0) if i<9 else (0,30)
        edge=2 if i==8 else 0
        yield job(BILAN,x,y,28+edge,30,'Points · '+str(i),avec_marge(partial(montant,i,True),0,0,edge,0))
        x,y=(28+i*24,30) if i<9 else (232,56)
        yield job(BILAN,x,y,24+edge,26,'Gain · '+str(i),avec_marge(partial(montant,i,False),0,0,edge,0))
    yield job(BILAN,0,64,14,16,'Gain · séparateur',inter)
    yield job(BILAN,204,56,27,29,'Gain · devise',devise)
    for x,y,title,fill,w in [(0,148,'EXP',(145,240,255),48.33),(96,148,'MONEY',(250,118,102),60.87),(0,168,'ITEM',(174,255,99),59.91)]:
        yield job(BILAN,x,y,96,20,'Bilan · '+title,partial(libelle,title,fill,w))

def palier(indice):
    # The multiplier remains an assembly of two signs of different size.
    t=Art(36,20)
    n=2+indice%2
    m=ImageChops.lighter(mask(t,'×',(6.33,7.19,7.86,7.81),wave=.4),
                         mask(t,str(n),(19.52,3.54,9.54,11.86),wave=.4))
    t.paint(grow(m,1.52*t.k),(25,15,23),(.07,.38))
    t.paint(m,brilliant(t,W,((148,238,255),(255,117,108))[indice//2],W,4,16))
    return t

def purification():
    t=Art(147,20)
    m=mask(t,'Purification Bonus!',(22.84,2.88,117.56,13.21),.076,.007,.51)
    p=Art(147,20)
    p.ink('M5.16 10 L15.47 10 M10.32 4.77 L10.32 15.18',W,1.95)
    m=ImageChops.lighter(m,p.image.getchannel('A'))
    t.paint(grow(m,1.46*t.k),(23,19,30),(.01,.28))
    t.paint(m,brilliant(t,W,(135,237,254),W,2.9,15))
    return t

def question():
    t=Art(64,40)
    m=ImageChops.lighter(mask(t,'Which will',(6.26,3.85,51.57,11.84),.091,wave=.43),
                         mask(t,'you choose?',(5.52,17.92,52.92,15.38),.087,wave=.36))
    t.paint(grow(m,1.82*t.k),(11,45,128),(.05,.4))
    t.paint(m,BLANC)
    return t

def roue(texte='Wheel Bonus!'):
    t=Art(240,36,12)
    m=mask(t,texte,(6.91,5.25,226.14,26.86),.062,.193,.48)
    base=grow(m,1.98*t.k)
    t.paint(base,(24,11,26),(.14,.46))
    t.paint(m,brilliant(t,W,(255,196,0),(255,253,105),6.16,31.9))
    # Metal reflection, limited to letters.
    l=round(18.47*t.k)
    glint=m.copy()
    glint.paste(0,(0,0,t.size[0],l))
    t.paint(glint,t.grad(((168,82,3),(255,238,40)),18.46,24.45))
    edge=t.mask()
    edge.paste(m,(round(.39*t.k),round(.95*t.k)))
    t.paint(ImageChops.subtract(m,edge),(255,255,170))
    return t

def progression(i,local=None):
    label,edge,centre=[('HP',(82,13,91),(226,163,247)),('STR',(158,43,53),(250,169,140)),
                       ('SPR',(127,46,142),(239,162,240)),('DEF',(30,61,150),(137,161,246)),
                       ('SPD',(23,83,4),(172,241,108))][i]
    t=Art(52,32,20)
    bubble='M16 21.67 C8.41 21.04 1.13 17.62 1.13 13.42 C1.13 7.59 10.77 3.04 22.53 3.04 C35.14 3.04 44.78 7.36 44.78 13.13 Q44.78 21.86 21.17 22.73 Q20.32 24.7 22.65 26.84 Q17.84 25.94 16 21.67'
    t.path(bubble,(20,16,30,142),(20,16,30,117),2.02,at=(1.34,2.91))
    t.path(bubble,W,W,2.08)
    t.oval(1.71,3.43,42.5,18.42,t.grad((W,centre),2,11))
    t.oval(2.02,11.4,41.59,10.05,t.grad((centre,W),11.61,23))
    arrow='M32.47 19.87 Q36.97 16.97 36.87 10.14 L33.82 10.14 L40.15 2.71 L46.47 10.25 L43.06 10.25 Q42.36 19.17 32.47 19.87'
    t.path(arrow,t.grad(((255,0,20),(255,198,181)),8,19),W,1.12)
    if local:label=local
    width=22.42 if i==0 else 24.3
    m=mask(t,label,(22.39-width/2,7.58,width,10.18),.073,wave=.17)
    t.paint(grow(m,1.39*t.k),edge,(0,.24))
    t.paint(m,W)
    return t

def extras(job):
    from techniques import effet
    yield job(BILAN,17,88,147,20,'Bilan · Purification Bonus!',purification)
    for i,c in enumerate([(137,233,251),(255,122,103)]):
        yield job(BILAN,20,108+20*i,120,20,'Bilan · Wisp Bonus! '+str(i),
                  partial(effet,120,20,'Wisp Bonus!',(W,c,W),(8.64,2.25,101.74,14.04),1.49,.024))
        for n in range(2):
            yield job(BILAN,180+n*40,88+20*i,36,20,'Bilan · multiplicateur '+str(2+n)+' · '+str(i),
                      partial(palier,i*2+n))
    yield job(BILAN,192,128,64,20,'Bilan · Bonus!',partial(effet,64,20,'Bonus!',(W,(165,251,43),W),(2.65,3.57,55.57,12.58),1.6,.023))
    yield job(BILAN,192,148,64,40,'Bilan · Which will you choose?',question)
    yield job(BILAN,0,188,240,36,'Bilan · Wheel Bonus!',roue)
    for i,nom in enumerate(('HP','STR','SPR','DEF','SPD')):
        yield job('3f523d168b87f82e',56*(i%2),32*(i//2),52,32,'Progression · '+nom,partial(progression,i))
