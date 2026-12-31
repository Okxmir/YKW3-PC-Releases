"""Separate labels, badges and numerical values from the team panel."""
import numpy as np
from PIL import Image,ImageChops
from drawing import Art,grow
from stamps import mask,CHARBON,BLANC
from pictograms import W,K

TEAM='6d9e9080cac72f84'
RPG='5338025df192f34e'
BLEU=(17,31,86)

def titre():
    t=Art(168,32,12)
    m=ImageChops.lighter(mask(t,'Yo-kai',(8.43,12.58,64.12,16.12)),mask(t,'Friends',(79.54,12.32,68.94,15.92)))
    m=m.transform(t.size,Image.Transform.AFFINE,(1,0,0,.065,1,-1.3*t.k),Image.Resampling.BICUBIC)
    t.paint(grow(m,2*t.k),BLANC)
    t.paint(m,CHARBON)
    return t

def montre():
    t=Art(160,20,12)
    m=ImageChops.lighter(mask(t,'Watch',(34.28,1.93,50.73,12.62)),mask(t,'Rank',(91.12,2.38,44.86,12.44)))
    t.paint(grow(m,1.04*t.k),CHARBON,(.81,1.38))
    t.paint(m,BLANC)
    return t

def nom():
    t=Art(122,26)
    lo=(151,125,179)
    t.path('M.91 15.55 L6.54 6.69 L114 3.08 L121.33 12.22 L115.01 22.09 L8.99 25.11',lo)
    t.path('M.91 15.35 L6.54 5.85 L113.7 1.15 L120.74 10.74 L114.54 20.25 L8.68 24.36',
           t.grad(((188,202,238),(249,252,255)),5,19),(191,200,234),.76)
    t.path('M5.2 14.06 L8.29 9.94 L111.19 5.61 L115.12 10.26 L112.04 14.84 L8.63 19.55',
           t.grad(((166,184,229),(176,192,233)),9,16))
    t.ink('M7.73 7.07 L113.08 2.07',(253,250,255),.81)
    mask_x=np.arange(t.size[0],dtype=np.float32)/t.k
    center=np.exp(-((mask_x-62)/18.62)**2)
    shine=Image.fromarray(np.repeat(np.rint(center*117)[None,:],t.size[1],axis=0).astype(np.uint8))
    t.paint(ImageChops.multiply(t.image.getchannel('A'),shine),W)
    return t

def etiquette(text,w,h,ink,outline,size,y=1.6):
    t=Art(w,h,20)
    m=mask(t,text,((w-size[0])/2,y,size[0],size[1]),.081,wave=.68)
    t.paint(grow(m,1.04*t.k),outline,(.33,.49))
    t.paint(m,ink)
    return t

def chiffre(i,kind):
    # The white counts are tinted by the PICA stage at draw time.
    if kind=='lv':
        t=Art(16,16,24);w=6.14 if i==1 else 10.21;h=11.15
        m=mask(t,str(i),((16-w)*.5-.44,1.85,w,h),skew=.135,wave=0.)
        t.paint(grow(m,1.25*t.k),BLEU,(.69,.99))
        t.paint(grow(m,.84*t.k),(30,62,136));t.paint(m,W)
    elif kind=='hp':
        t=Art(11,12,24)
        w=5.31 if i==1 else 8.56
        t.paint(mask(t,str(i),((11-w)*.5,.9,w,10.22),wave=0.),W)
    elif kind=='page':
        t=Art(10,10,24)
        w=4.62 if i==1 else 7.48
        t.paint(mask(t,str(i),((10-w)*.5,.56,w,8.73),wave=0.),W)
    return t

def grade(c,w,h):
    t=Art(w,h,16 if w>20 else 22)
    width={'E':.52,'D':.7,'C':.72,'B':.64,'A':.77,'S':.6}[c]*w
    k=h/32
    # Draw once for the large watch and again for the miniature badge.
    m=mask(t,c,((w-width)*.5-(.32 if w>20 else .22),3.7*k,width,24.32*k),skew=.013,wave=1.)
    if c=='S':t.paint(grow(m,3.04*k*t.k),W)
    t.paint(grow(m,1.97*k*t.k),CHARBON)
    def hue(p,q):return t.grad((p,q),h*.24,h*.8)
    f={'E':((167,142,171),(150,132,161)),'D':((129,214,250),(100,195,232)),
       'C':((155,229,50),(115,198,39)),'B':((255,49,9),(244,142,3)),
       'A':((255,252,187),(255,193,2)),'S':((53,35,77),(108,39,239))}[c]
    col=hue(*f)
    if c in 'AS':
        a=np.array(col)
        a[round(h*.56*t.k):,:,:]=np.array(hue(f[1],f[1] if c=='A' else f[0]))[round(h*.56*t.k):,:,:]
        col=Image.fromarray(a)
    t.paint(m,col)
    return t

def roue():
    t=Art(52,52,16)
    t.dot(26,26,25.39,CHARBON)
    blade='M24.22 21.67 C19.22 26.81 6.02 24.76 5.28 18.94 Q10.59 1.86 31.32 3.74 C26.62 6.02 23.88 14.32 24.22 21.67'
    for i,c in enumerate([(224,124,170),(146,215,74),(87,193,224),(158,139,203)]):
        a=Art(52,52,16)
        a.path(blade,c)
        t.image.alpha_composite(a.image.rotate(-90*i))
    return t

def barre():
    t=Art(40,10,20)
    t.path('M0 6.74 L39.68 0.51 L39.9 9.21 L0 9.44',t.grad(((110,9,12),(90,13,16)),1,9))
    return t

def equipe(job):
    yield job(TEAM,0,0,168,32,'Équipe · Yo-kai Friends',titre)
    yield job(TEAM,0,66,160,20,'Équipe · Watch Rank',montre)
    yield job(TEAM,458,0,52,52,'Équipe · rang de la montre',roue)
    yield job(TEAM,160,48,122,26,'Équipe · plaque de nom',nom)
    yield job(TEAM,416,0,40,10,'Équipe · fond des points de vie',barre)
    for i,c in enumerate('EDCBAS'):
        yield job(TEAM,168+40*i,0,40,32,'Équipe · grand rang '+c,grade(c,40,32))
        yield job(RPG,192+20*(i%3),36+17*(i//3),20,17,'Équipe · petit rang '+c,grade(c,20,17))
    yield job(TEAM,322,56,30,14,'Équipe · Lv',etiquette('Lv',30,14,W,BLEU,(18.6,9.37),1.98))
    yield job(TEAM,352,56,24,11,'Équipe · HP',etiquette('HP',24,11,CHARBON,W,(18.23,7.77),1.19))
    yield job(TEAM,160,74,40,12,'Équipe · EXP',etiquette('EXP',40,12,CHARBON,W,(26.84,8.23)))
    yield job(TEAM,208,74,40,12,'Équipe · Exp.',etiquette('Exp.',40,12,CHARBON,W,(28.5,8.24)))
    for i in range(10):
        yield job(RPG,144+16*(i%7),16*(i//7),16,16,'Niveau · '+str(i),chiffre(i,'lv'))
        yield job(RPG,i*11,16,11,12,'Valeur · '+str(i),chiffre(i,'hp'))
        yield job(RPG,i*10,28,10,10,'Page · '+str(i),chiffre(i,'page'))
