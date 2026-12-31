"""Dressing of original dialogues, choice windows and names. The tail, reflection, cursor and frame retain their PICA animations."""
from PIL import Image,ImageChops,ImageFilter
import numpy as np
from drawing import Art,finish,avec_marge
from pictograms import W

ENCRE=(42,34,36)
VIOLET=(106,22,141)

def bulle(v):
    t=Art(112,74)
    # Right cap only. The mesh mirrors it at x=0 then stretches texels 0..4
    # to form the middle section. The inner aperture must stay transparent.
    t.path('M0 0 C32 0 62 .55 82 8 C101 14 110 22 110 35.9 C110 49.6 101 57.8 83 63.8 C63 71.2 33 73 0 73',VIOLET if v else ENCRE)
    t.path('M0 2.04 C33 2.04 60 2.78 80 9.1 C98.1 15.1 104.1 23.8 104.1 35.9 C104.1 48.5 98.1 55.8 80 61.5 C59.8 67.8 31 69.55 0 69.55',W)
    inside=t.path('M0 4.04 C33 4.04 59 4.52 78 10.1 C95.9 15.54 99.87 23.3 99.87 35.9 C99.87 48.2 95.35 54.42 78 59.55 C59 64.93 31 66.15 0 66.15',W)
    t.image.putalpha(ImageChops.subtract(t.image.getchannel('A'),inside))
    return t

def pastilles(v):
    x,y=np.meshgrid((np.arange(128)+.5)/4,(np.arange(256)+.5)/4)
    # Two interleaved rows. The PICA layer is translated in X each frame.
    def points(u,v):
        return np.hypot((x-u+4)%8-4,(y-v+4)%8-4)
    m=np.minimum(points(2,2),points(6,6))
    k=np.clip((y-.5)/63.,0,1)
    strength=np.clip(.5+(1.84-m)*2.65,0,1)*np.sin(k*np.pi*.575)
    if v:r,g=252-23.8*k-7.5*strength,246-55*k-16.5*strength
    else:r,g=255-41.6*k-44*strength,255-12*k-16*strength
    a=202+52*(1-(1.-k)**2)+1.4*strength
    return np.rint(np.stack([r,g,255+0*x,a],axis=2)).clip(0,255).astype('uint8')

def cartouche(v):
    t=Art(130 if v else 127,30)
    ink=VIOLET if v else ENCRE
    accent=(226,162,251) if v else (255,207,100)
    low=(246,221,255) if v else (255,241,172)
    high=(238,221,246) if v else (252,240,186)
    t.path('M4 13 L115 2.7 Q116.3 2.4 117.1 3.8 L125.6 18.5 L121.8 24.9 L10.9 28.7 L7.8 27.1',ink)
    if v:
        t.path('M116 9 C117 3 127 8 124 2.7 C129 5 126 7 125 7.7 C120 9.6 126 12.5 124 15 L122.3 21.3 L117.2 13.2',VIOLET)
        t.dot(127.1,8.4,.75,VIOLET)
    face='M2 9.35 L5.55 4.2 L114.85 2.12 L121.5 16.9 L118.2 23.35 L7.3 26.65'
    t.path(face,t.grad((W,low),5,27))
    t.path('M6.5 11 L9.5 8.2 L115.4 5 L119 12.4 L6.5 15.3',t.grad(((254,251,227),high),4,14))
    t.path('M6.32 15.7 L119.16 12.74 L121.34 17 L119.45 20.48 L9.32 23.68',t.grad((accent,low),20,26))
    t.ink('M7.75 16 L118.76 12.95',(255,254,232,218),.54)
    t.ink('M3.3 9.9 L6.2 5.38 L113.9 3.26',(255,255,255,225),.82)
    t.ink('M9.6 25.75 L117.46 22.56',(255,255,244,158),.54)
    return t

def queue(v):
    t=Art(24,40)
    if not v:
        t.path('M.35 40 L5.54 38 Q5.2 20.4 19.2 6.72 Q20.65 5.6 21.26 6.72 C16 15 13.68 24.34 20.6 32 L24 31.7 L24 34.1 L6 40',ENCRE)
        t.path('M7.15 40 L11.32 37.44 C6.13 29.96 10.8 17.7 19.43 7.98 C14.29 16.92 13.36 26.1 18.47 34.3 L24 32.92 L24 35.5 L9.25 40',W)
    else:
        t.path('M.15 40 Q5.48 38 4.7 35.5 C.3 23.22 12.4 23.7 9.48 17 C7.72 13.2 14.55 7.02 20.82 6.1 Q22.1 5.9 20.68 7.65 C12.1 15.62 26.2 17.13 20.74 26 C17.4 31.54 20.1 32.05 24 31.2 L24 34.44 L7.02 40',VIOLET)
        t.path('M6.73 40 Q9.22 38.96 10 37.94 C3 26.4 15.3 25.57 12.64 18.5 Q9.86 12.82 19.06 8.23 C12.8 15.52 22.24 18.08 17.44 25.75 Q12.97 35.14 24 33.36 L24 35.5 L11.88 40',W)
    return t

def avancer():
    t=Art(24,24,24)
    shape='M11.5 22.25 L1.05 10.96 L4.16 10.96 C4.55 5.84 8.86 3.18 13.41 4.65 C15.74 5.27 12.59 1.03 18.6 .46 C16.04 3.27 23.8 6.46 18.1 10.96 L21.51 10.96'
    t.path(shape,(59,55,147),at=(1.34,1))
    t.path(shape,t.grad(((254,107,111),(206,23,36)),2,21),(155,25,40),.28)
    t.ink('M6.25 8.1 Q8.35 4.68 12.56 5.55 Q16.77 6.58 16.23 3.05',(255,178,177),.52)
    t.dot(11.02,11.44,4.76,(255,255,242))
    t.dot(10.03,12.32,2.77,(191,15,28))
    t.dot(8.88,11.33,.79,W)
    return t

def choix(height,bleu):
    t=Art(54,height)
    edge=(32,113,168) if bleu else (251,129,8)
    pale=(172,215,255) if bleu else (255,219,83)
    light=(234,244,255) if bleu else (255,245,194)
    t.box(.08,.14,53.84,height-.28,(height-.28)/2,edge)
    # Three pieces, with the centre stretched over the width of the answer.
    # Both caps have horizontal tangents where they meet it.
    h=height-7.9
    t.box(4.05,1.81,45.9,h,h/2,t.grad((pale,light),height*.35,height-8))
    return t

def ombre():
    t=Art(54,44,12)
    mask=t.box(2.6,2.6,48.8,38.8,19.4,None)
    t.glow(mask,(17,14,30,112),1.38)
    return t

def pointeur(i):
    # The former flat orange flame merged with the orange button. Preserve its
    # three animation poses, surround each with the same thin white keyline.
    t=Art(16,18,24)
    cap=[
       'M8 5 Q10 1.72 13.78 2.71 Q11.01 2.96 10.82 5.29',
       'M8 5 Q9.44 .96 14 2.28 Q10 2.04 11.02 5.29',
       'M8 5 Q11 2.88 9.79 .93 Q13.29 2.1 11.02 5.29'][i]
    shape=cap+' C17.32 8.58 13.62 17.1 7.61 17.1 C-.63 17.1 -.72 4.78 8 5'
    t.path(shape,(244,111,8),(255,253,211),.72)
    # It is behind the button. Keep the exposed tip contiguous and avoid
    # a partially occluded tick or printed mark.
    t.ink('M10.16 5.18 Q12.72 5.98 12.69 8.03',(255,174,42),.63)
    return t

def decors(win,job,carreaux):
    for v in (False,True):
        kind='Yo-kai' if v else 'humain'
        yield job(win,0,74*int(v),112,74,'Bulle · '+kind,bulle(v))
        yield job(win,112,40+int(v)*30,130 if v else 127,30,'Cartouche · '+kind,cartouche(v))
        yield job(win,112+24*int(v),0,24,40,'Pointe · '+kind,queue(v))
        code='d50622e52aa79f0b' if v else '428655edbbafc66b'
        yield job(code,0,0,32,64,'Trame · '+kind,pastilles(v))
    yield job(win,216,0,24,24,'Flèche des dialogues',avancer)
    for y,h,blue in [(0,44,False),(46,44,True),(136,36,False),(174,36,True)]:
        yield job(win,257,y,54,h,'Réponse '+('bleue ' if blue else 'orange ')+str(h),choix(h,blue))
    yield job(win,257,92,54,44,'Ombre des réponses',ombre)
    for n in range(3):
        yield job(win,368+n*16,128,16,18,'Choix · indicateur '+str(n+1),pointeur(n))
    yield job('bd7d5af9df9c9369',0,0,32,32,'Losanges de la réponse active',carreaux((255,128,5),64))
    yield job('064c29f164d7f675',0,0,32,32,'Losanges de la réponse inactive',carreaux((37,112,169),50))

def lecture(reduit=False):
    # The displayed frame starts 2 points to the right of the first cell.
    # Leave these 2 columns free, without moving the clickable area.
    t=Art(44 if reduit else 48,34 if reduit else 37,20)
    x,y=(.76,.73) if reduit else (3.03,.96)
    sx,sy=(.946,.91) if reduit else (1.,1.)
    t.oval(x+34*sx,y+27*sy,9.52*sx,7.88*sy,(137,146,148))
    t.path('M16 28 Q27 21 37 19 C45 23 43 30 36 30 Q31 34 25 34 Q17 34 16 28',
           (180,186,184),at=(x,y),scale=(sx,sy))
    bubble='M1.82 16.37 C-2.67 8.86 3.26 2.45 10.96 2.94 Q13.79 1.94 16.47 2.11 C19.85 -.33 25.07 -.98 29.16 2.07 C41.36 2.76 43.47 18.06 35.88 21.76 Q33.98 23.45 31.24 24.03 C29.49 30.79 18.81 34.58 12.21 29.06 Q2.06 26.47 1.82 16.37'
    t.path(bubble,t.grad(((245,250,250),(221,233,235)),1,30),at=(x,y),scale=(sx,sy))
    m=t.mask()
    from PIL import ImageDraw
    ImageDraw.Draw(m).ellipse(t.rect((x+4.89*sx,y+4.81*sy,26.06*sx,13.61*sy)),255)
    t.glow(m,(92,108,119,99),3.12)
    triangle='M11.24 8.46 Q11.24 6.37 13.11 7.12 L28.22 13.51 Q30.68 14.72 28.36 16.06 L13.04 23.95 Q11.24 24.85 11.24 22.83'
    t.path(triangle,ENCRE,W,1.56,at=(x,y),scale=(sx,sy))
    return t

def defilement(job):
    from techniques import effet
    from functools import partial
    h='04c17a6efd110441'
    yield job(h,78,32,52,39,'Dialogue · défilement',avec_marge(lecture,2,0,2,2))
    yield job(h,130,32,48,39,'Dialogue · défilement réduit',avec_marge(partial(lecture,True),2,3,2,2))
    yield job(h,70,100,180,28,'Mention · Congratulations!',avec_marge(partial(effet,180,25,'Congratulations!',
              (W,(255,205,24),(255,237,57)),(5.96,2.77,168.25,18.98),1.85,.012),0,2,0,1))
    yield job(h,42,229,172,25,'Mention · Waiting for Others to Skip...',partial(effet,172,25,'Waiting for Others to Skip...',
              (W,(245,243,250)),(5.88,3.98,159.37,16.76),1.47,0))
