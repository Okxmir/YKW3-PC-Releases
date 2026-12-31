"""Food dressing. Figures and answers remain independent sprites."""
from PIL import Image,ImageChops
from drawing import Art,grow
from stamps import mask

BORD=(190,50,5)
ROUGE=(213,51,3)
CLAIR=(255,249,182)
OMBRE=(20,7,10,224)

def verdict(ok):
    t=Art(364 if ok else 274,62 if ok else 63,10)
    if ok:
        m=mask(t,'Delicious!',(56.5,15.78,251.2,33.02),.131,wave=1.37)
    else:
        m=mask(t,'So hungry!',(17.5,12.7,239.14,36.73),.105,wave=1.35)
    bord=grow(m,4.35*t.k)
    t.glow(bord,(255,246,153,176),4.37)
    t.glow(bord,(255,250,151,179),2.57)
    t.paint(bord,ROUGE)
    t.paint(grow(m,1.77*t.k),(255,253,169))
    t.paint(m,(255,255,249))
    return t

def libelle(w,h,text,ink,r=2.88,shadow=2.68):
    t=Art(w,h,16)
    m=mask(t,text,ink,.079)
    b=grow(m,r*t.k)
    t.paint(b,OMBRE,(shadow,shadow))
    t.paint(b,BORD)
    t.paint(m,CLAIR)
    return t

def bonus():
    t=Art(140,39,12)
    m=mask(t,'Gold',(4.37,13.21,41.01,17.92),.078)
    m=ImageChops.lighter(m,mask(t,'drops',(54.94,13.6,49.34,18.48),.082))
    m=ImageChops.lighter(m,mask(t,'×',(115.77,14.4,16.96,16.2),wave=0))
    rim=grow(m,2.95*t.k)
    t.paint(rim,(11,4,8,246),(2.65,2.8))
    t.paint(rim,BORD)
    t.paint(m,CLAIR)
    return t

def chiffre(k,c):
    if k==0:
        t=Art(20,22)
        w=[11.43,7.15,10.43,11.67,10.58,10.76,12.18,11.76,11.64,12.17][c]
        g=mask(t,str(c),(9.19-w/2,3.01,w,14.93),wave=.4)
        b=grow(g,1.52*t.k)
        t.paint(b,OMBRE,(1.59,1.78))
        t.paint(b,(171,94,12))
        t.paint(g,t.grad(((255,247,146),(253,212,89)),4,18))
        return t
    large=k==2
    t=Art(38 if large else 28,44 if large else 32,14)
    wd=[22.8,11.75,19.36,21.64,22.72,18.77,21.97,22.68,22.4,22.35][c]
    hh=27.66
    cx,cy,r1,r2,s=(17.14,19.97,4.78,1.91,2.77) if large else (13.09,15.46,3.39,1.35,2.04)
    if not large:wd*=.73;hh*=.715
    m=mask(t,str(c),(cx-wd/2,cy-hh/2,wd,hh),wave=.62)
    b=grow(m,r1*t.k)
    t.paint(b,(10,4,6,245),(s,s))
    t.paint(b,BORD)
    t.paint(grow(m,r2*t.k),CLAIR)
    t.paint(m,t.grad(((255,138,39),(238,92,9)),cy-hh*.48,cy+hh*.52))
    return t

def barre(grande):
    t=Art(25 if grande else 15,42 if grande else 22,16)
    if grande:
        s='M17.87 3.74 L3.57 35.14'
        t.path(s,None,(11,5,8,231),7.04,at=(2.51,2.68))
        t.ink(s,BORD,6.69)
        t.ink(s,CLAIR,2.53)
    else:
        s='M10.26 2.99 L3.31 17.68'
        t.path(s,None,OMBRE,4.48,at=(1.34,1.42))
        t.ink(s,(157,80,11),4.31)
        t.ink(s,(255,236,134),1.85)
    return t

def bulle(ok,texte=None):
    t=Art(42 if ok else 54,34,14)
    vals=[((237,253,255),(140,242,255),(55,159,241),(20,56,131,190)),
          ((255,254,232),(255,255,165),(251,120,31),(111,18,8,185))]
    face,txt,rim,shadow=vals[int(not ok)]
    left,top,w,h=(1.9,1.96,37.22,23.36) if ok else (5.72,3.31,43.32,22.6)
    tail='M14.2 21.3 L11.01 31 Q18.7 25.72 26.4 23.78' if ok else 'M20.03 22.97 L17.32 31.4 Q23.71 26.4 32.07 23.25'
    t.oval(left+.87,top+1.07,w,h,shadow)
    t.path(tail,shadow,at=(.87,1.07))
    t.oval(left,top,w,h,face)
    t.path(tail,face)
    m=mask(t,texte or ('OK' if ok else 'COOL!'),((7.46,6.62,25.79,13.51) if not texte or len(texte)<=2 else
        (4.72,7.28,30.43,12.19)) if ok else (5.21,7.86,42.71,12.79),spacing=.08,skew=.104)
    t.paint(grow(m,1.84*t.k),rim)
    t.paint(grow(m,.52*t.k),txt)
    t.paint(m,(255,246,119) if not ok else txt)
    return t

def manette(c):
    small=c=='X'
    t=Art(80 if small else 108,64 if small else 88,9)
    # Draw against the full, continuously animated touch surface. Both ellipse
    # axes follow the PICA source; the same printed mark is used in each pose.
    palette={
        'A':((195,23,23),(241,87,92),(255,196,176)),
        'B':((166,106,16),(232,172,54),(255,233,147)),
        'Y':((17,121,89),(58,193,137),(181,242,201)),
        'X':((30,59,132),(113,153,242),(216,229,255))}
    edge,top,bottom=palette[c]
    u=t.w/108;v=t.h/88
    t.oval(.57*u,.57*v,106.86*u,86.86*v,t.grad((tuple(int(q*.72) for q in edge),edge),.82*v,71*v),
        tuple(int(q*.72) for q in edge),.76*u)
    t.oval(1.38*u,1.52*v,105.2*u,84.8*v,edge,(*bottom,144),1.01*u)
    m=t.oval(8.67*u,5.07*v,90.68*u,76.72*v,t.grad((top,bottom),6*v,78*v))
    # Painted diamonds taper with the curvature of the button.
    pattern=t.mask()
    from PIL import ImageDraw
    d=ImageDraw.Draw(pattern)
    for j in range(10):
        for i in range(-1,11):
            x=(10.27*i+4.75+5.13*(j%2))*u
            y=(7.1+j*8.01)*v
            d.polygon([(round((x+xx*u)*t.k),round((y+yy*v)*t.k)) for xx,yy in ((-3.63,0),(0,-2.89),(3.63,0),(0,2.89))],fill=255)
    t.paint(ImageChops.multiply(m,pattern),(*edge,79))
    t.oval(8.67*u,5.07*v,90.68*u,76.72*v,None,(254,254,233,108),.73*u)
    key={'Y':'M37 27 L54 46 L71 27 M54 46 L54 61',
         'B':'M40 26 L58 26 C71 26 71 43 58 43 L40 43 M40 43 L59 43 C74 43 74 61 59 61 L40 61 L40 26',
         'X':'M39 26 L69 61 M69 26 L39 61',
         'A':'M37 61 L53 26 L55 26 L71 61 M42.6 50 L65.4 50'}[c]
    for width,color in ((10.17,(255,254,244)),(7.23,(44,32,31))):
        t.path(key,None,color,width*u,scale=(u,v))
    return t

def repere(c):
    t=Art(34,34,14)
    col={'A':(187,36,47),'B':(190,123,18),'Y':(31,141,80),'X':(50,87,171)}[c]
    bright={'A':(255,215,211),'B':(255,238,156),'Y':(197,255,190),'X':(191,224,255)}[c]
    t.dot(17,17,15.46,(*col,88))
    t.oval(2,2,30,30,None,bright,3.8)
    t.oval(2.84,2.84,28.32,28.32,None,col,2.12)
    path={'Y':'M11 10 L17 17 L23 10 M17 17 L17 24','B':'M12 10 L19 10 C24 10 24 16.77 19 16.77 L12 16.77 L19 16.77 C25 16.77 25 24 19 24 L12 24 L12 10',
        'X':'M12 10 L22 24 M22 10 L12 24','A':'M10.7 24 L16.96 10 L23.3 24 M13 19 L21 19'}[c]
    t.ink(path,bright,4.84)
    t.ink(path,col,3.14)
    return t

def jeton():
    t=Art(28,28)
    t.dot(15.09,15.12,12.11,OMBRE)
    t.oval(.8,.8,24.8,24.8,t.grad(((255,247,143),(255,220,10)),4,22),(183,59,8),1.61)
    t.oval(4.9,5.37,16.75,16.24,t.grad(((255,166,1),(255,242,58)),6,21),(255,254,160),1.13)
    t.path('M12.84 7.59 L14.99 11 L19.22 11.55 L16.21 14.54 L16.77 18.84 L12.88 16.77 L9 18.89 L9.55 14.74 L6.46 11.68 L10.64 11.1',t.grad(((247,176,3),(202,95,5)),9,18))
    t.ink('M4.6 9.69 Q6.57 4.52 11.64 4.05',(255,255,247),1.22)
    return t

def repas(source,job):
    yield job(source,0,0,274,63,'So hungry!',verdict(False))
    yield job(source,0,63,364,62,'Delicious!',verdict(True))
    yield job(source,3,128,63,32,'Score',libelle(63,32,'Score',(4.16,5.53,51,18.95),3,2.87))
    yield job(source,1,168,59,31,'bites',libelle(59,31,'bites',(5.63,5.32,43.89,16.71),3,2.94))
    yield job(source,72,168,140,39,'Gold drops',bonus)
    yield job(source,295,24,34,18,'bites · compteur',libelle(34,18,'bites',(3.8,2.89,25.79,11.06),1.48,1.64))
    yield job(source,408,24,66,24,'Perk',libelle(66,24,'Perk',(6.38,4.22,49.94,14.18),2.02,2.53))
    yield job(source,364,24,42,34,'OK',bulle(True))
    yield job(source,414,198,54,34,'COOL!',bulle(False))
    # The following row contains three particle glints with additive
    # blending. Only the actual coin and multiplier belong to the counter.
    count=Art(51,32)
    count.image.alpha_composite(jeton().image,(0,0))
    times=libelle(19,18,'×',(3.61,2.79,10.48,10.44),1.85,1.67)
    count.image.alpha_composite(times.image,(31*count.k,12*count.k))
    yield job(source,408,56,51,32,'Goutte et multiplicateur',count)
    for k,(x,y,step,w,h) in enumerate(((278,0,21,20,22),(72,128,32,28,32),(0,208,38,38,44))):
        for i in range(10):
            yield job(source,x+step*i,y,w,h,f'Chiffre {i} · {h}',chiffre(k,i))
    for x,y,w,h in ((278,24,15,22),(384,208,25,42)):
        yield job(source,x,y,w,h,'Barre · '+str(h),barre(h==42))
    for i,c in enumerate('XAYB'):
        yield job(source,400+40*(i%2),120+40*(i//2),34,34,'Repère · '+c,repere(c))
    for i,c in enumerate('ABYX'):
        x,y,w,h=(112*i,248,108,88) if i<3 else (0,344,80,64)
        yield job('8474488030d8ddcf',x,y,w,h,'Plat · '+c,manette(c))
