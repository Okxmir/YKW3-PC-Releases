"""Punctuation and symbols of the winning screen and purse."""
from functools import partial
from PIL import ImageChops
from drawing import Art,grow
from techniques import brilliant
from applications import symbole
from stamps import mask
from pictograms import W

def forme(t,c,x,y,w,h,lean):
    if c=='B':
        return symbole(t,(x,y+.09*h,w,h*.82))
    def path(line):
        q=Art(t.w,t.h,t.k)
        q.path(line,W,at=(x,y),scale=(.01*w,.01*h))
        return q.image.getchannel('A')
    if c=='$':
        s=mask(t,'S',(x,y+.123*h,w,h*.763),wave=0)
        m=ImageChops.lighter(s,path('M40 0 L58 0 L58 100 L40 100'))
    elif c=='£':
        m=path('M2 42 L19 42 L18 32 C15 1 61 -9 93 9 L85 32 C58 18 42 21 47 42 L77 42 L77 59 L47 59 L43 76 L98 73 L100 96 L4 100 L2 81 Q19 77 19 59 L2 59')
    elif c=='€':
        m=path('M100 8 L91 29 Q59 11 46 32 L82 32 L82 47 L39 47 L39 54 L82 54 L82 69 L46 69 Q58 86 91 72 L99 93 Q39 116 17 69 L0 69 L0 54 L12 54 L12 47 L0 47 L0 32 L17 32 Q36 -14 100 8')
    elif c=='원':
        b=Art(t.w,t.h,t.k)
        b.oval(x+.03*w,y+.055*h,.586*w,.364*h,W)
        a=Art(t.w,t.h,t.k)
        a.oval(x+.19*w,y+.165*h,.266*w,.144*h,W)
        r=ImageChops.subtract(b.image.getchannel('A'),a.image.getchannel('A'))
        m=ImageChops.lighter(r,path('M1 45 L67 44 L67 55 L43 58 L43 72 L25 72 L25 58 L1 58 M75 0 L94 0 L94 77 L75 77 L75 70 L54 70 L54 60 L75 60 M6 66 L21 66 L21 85 L98 84 L98 99 L6 99'))
    elif c==',':
        m=path('M57 0 C107 0 124 62 37 100 L20 84 L44 62 C-10 62 -8 0 57 0')
    else: raise ValueError(c)
    if lean:
        from PIL import Image
        m=m.transform(t.size,Image.Transform.AFFINE,(1.,lean,-lean*(y+h*.5)*t.k,0.,1.,0.),Image.Resampling.BICUBIC)
    return m

def jeton(w,h,c,box,genre):
    t=Art(w,h,24)
    x,y,a,b=box
    m=forme(t,c,x,y,a,b,.141 if genre==2 and c in '$£' else 0)
    if not genre:t.paint(m,W)
    else:
        t.paint(grow(m,t.k*(1.46 if genre==2 else .81)),(39,19,21),(.13,.21 if genre==1 else .49))
        t.paint(m,brilliant(t,(255,254,182),(255,182,0),(255,220,10) if genre==2 else (255,252,174),y+1,y+b-.75))
    return t

def signes(job):
    from victory import BILAN
    from applications import WALLET
    for i,(x,y,w,h,c,box) in enumerate([
        (15,64,15,16,',',(2.92,2.44,8.64,10.94)),(32,56,28,30,'$',(3.9,1.66,19.86,25.19)),
        (60,56,28,30,'£',(3.46,3.54,20.56,21.64)),(88,62,22,24,'$',(3.79,3.29,14.57,16.98)),
        (112,60,22,26,'€',(2.73,2.85,15.87,18.64)),(134,58,26,28,'원',(3.44,3.28,19.36,20.11))]):
        yield job(BILAN,x,y,w,h,'Gain · '+c+' · '+str(i),partial(jeton,w,h,c,box,2))
    for x,y,w,h,c,box,style in [
        (136,0,8,16,',',(1.18,8.58,4.59,6.17),1),
        (216,136,16,16,'$',(1.05,1.,13.06,13.71),1),(232,138,14,14,'원',(1.5,2.73,10.52,10.01),1),
        (216,152,16,16,'€',(1.27,1.28,10.16,13.39),1),(232,152,16,16,'£',(1.25,1.31,11.95,13.25),1),
        (216,168,12,12,'$',(.12,.06,10.93,11.73),0),(232,168,14,12,'원',(1.55,1.25,9.82,10.26),0),
        (232,184,12,14,'£',(1.01,1.29,9.16,10.99),0),(246,184,10,14,'€',(.76,1.74,9.,10.33),0),
        (96,210,12,14,'B',(1,2.09,10.12,11.56),0)]:
        yield job(WALLET,x,y,w,h,'Porte-monnaie · '+c+' · '+str(style),partial(jeton,w,h,c,box,style))
