"""Yo-kai Pad board, contextual buttons and labels of both states."""
import numpy as np
from PIL import Image,ImageChops,ImageDraw
from drawing import Art,finish
from pictograms import W, K, journal, sac, quetes, aide, outils, trophees
from stamps import application,LIBELLES,badge,mask,CHARBON,BLANC

HEADER='d6bad5a4a915510a'
WALLET='5338025df192f34e'
def disque(kind):
    if kind=='or':
        t=Art(66,66,12)
        t.dot(33.32,34.1,31.31,(28,9,47,38))
        t.dot(31.48,31.48,31.09,(255,126,0))
        t.oval(4.44,2.1,54.1,53.79,t.grad(((255,206,41),(255,241,185)),21,52))
    elif kind=='normal':
        t=Art(57,57,12)
        # Keep the shadow outside the pale, translucent disc.
        a=t.dot(29.59,29.52,27.28,None)
        b=t.dot(27.29,27.29,27.05,None)
        t.paint(ImageChops.subtract(a,b),(21,12,53,47))
        t.paint(b,(255,255,255,102))
    else:
        t=Art(36,36,12)
        t.dot(18,18,17.92,(255,255,255,102))
    return t

def titre():
    return badge(Art(128,19),[('Yo-kai Pad',(3,1.55,99.5,15.12))],rim=1.48)

def page(i):
    t=Art(18,16,18)
    t.box(0,7,18,2,0,(255,255,255,171))
    t.dot(9,8,4.59 if not i else 6.65,(254,250,255,215 if i else 179))
    if i:
        t.ink(['','M7.22 5.48 L9.12 4.87 L9.12 11.14 M7.25 11.14 L11.12 11.14',
               'M6.85 5.72 C7.62 3.92 11.22 4.12 11.19 6.09 C11.1 7.64 7.37 8.44 6.96 11.14 L11.62 11.14',
               'M6.97 5.62 C8.41 3.55 13.86 5.36 9.02 7.72 C12.94 7.82 11.56 13.01 6.73 10.77'][i],CHARBON,1.42)
    return t

def epaule(c,active):
    t=Art(12,11,24)
    t.box(.36,.3,11.28,10.4,2.57,(255,255,248,241 if active else 191))
    col=(31,20,45) if active else (89,79,115)
    if c=='L':
        t.ink('M4.03 2.45 L4.03 8.41 L8.3 8.41',col,1.51)
    else:
        t.ink('M3.65 8.6 L3.65 2.43 L6.16 2.43 C9.15 2.43 9.03 5.69 6.51 5.69 L3.65 5.69 M5.92 5.85 L8.56 8.53',col,1.41)
    return t

def fleche():
    # The original texture is a half-chevron mirrored around the first scanline.
    t=Art(16,21,24)
    t.path('M7.81 0 L14.87 0 L5.27 19.9 Q3.86 22.05 2.49 19.84 Q.62 16.97 1.65 14.85',(255,254,255,242))
    t.path('M9.79 0 L12.55 0 L4.25 16.94 Q3.96 17.73 3.35 16.57 L3.34 15.18',(179,199,251))
    return t

def keycap(c,i):
    t=Art(16,16,20)
    colors=[(181,21,36),(24,103,71),(42,71,143),(171,99,15)]
    t.dot(7.98,7.99,7.64,colors[i])
    t.ink({'A':'M4.67 11.74 L7.93 4.03 L8.2 4.03 L11.49 11.74 M5.7 9.4 L10.69 9.4',
        'Y':'M4.81 4.07 L8.03 8.56 L11.24 4.07 M8.03 8.56 L8.03 11.95',
        'X':'M5.2 4.2 L10.84 11.96 M10.82 4.14 L5.14 11.96',
        'B':'M5.35 4.03 L8.87 4.03 C11.69 4.03 11.67 7.7 8.9 7.7 L5.35 7.7 L9.17 7.7 C12.17 7.7 12.22 11.92 9.12 11.92 L5.35 11.92 L5.35 4.03'}[c],W,1.68)
    return t

def retour():
    t=Art(48,16,16)
    t.image.alpha_composite(keycap('B',3).image.resize((256,256),Image.Resampling.LANCZOS))
    t.path('M17 11.93 L27.7 3.33 L27.7 7.98 L34.52 7.98 C45.8 7.98 44.68 2.97 37.53 .72 C49.97 1 50.97 10.63 38.12 11.97',(169,100,16))
    return t

def fond(c):
    # Buttons are assembled from mirrored endcaps. Keep the first column
    # completely flat, to match the long central stretched strip.
    t=Art(24,32)
    if c<4:
        cols=[((181,123,33),(244,194,81),(255,238,199)),((209,31,34),(255,117,117),(255,215,207)),
              ((35,120,86),(86,202,145),(212,246,223)),((56,90,175),(116,150,255),(223,232,255))]
        a,b,d=cols[c]
        t.path('M0 0 L4.1 0 C16.86 0 24 11.23 24 21.32 Q24 26.65 21.67 32 L0 32',a)
        t.path('M0 1.41 L3.84 1.41 C13.62 1.41 20.25 10.2 20.25 20.24 Q20.2 28.64 15.87 32 L0 32',t.grad((b,d),14,31))
    else:
        m=t.path('M0 .03 L4.06 .03 C16.88 .03 24 11.45 24 21.32 Q24 26.68 21.86 32 L0 32',(0,0,0,134))
        if c==4:
            t.image=Image.new('RGBA',t.size)
            t.glow(m,(12,10,26,125),1.22,0,2.65)
    return t

def menu(job,icons,labels,buttons):
    for (x,y,f,lib) in [(0,0,quetes,'Quests'),(168,0,sac,'Inventory'),(224,0,journal,'Diary'),
                        (280,0,aide,'Help'),(392,0,outils,'Settings'),(0,56,trophees,'Trophies'),
                        (56,56,sac,'Sac II'),(168,112,sac,'Sac III')]:
        yield job(icons,x,y,56,56,'Application · '+lib,f)
    import pictograms as pictos
    for i,f in [(1,pictos.cloche),(2,pictos.medailles),(10,pictos.musique),(11,pictos.films),
                (12,pictos.meteo),(13,pictos.magazine),(14,pictos.insigne),(15,pictos.duel),
                (16,pictos.spots),(17,pictos.avis),(18,pictos.cercle),(20,pictos.patte),
                (21,pictos.lampe),(22,pictos.pyramide)]:
        yield job(icons,(i%8)*56,(i//8)*56,56,56,'Application · '+f.__name__,f)
    yield job(icons,448,224,32,32,'Connexion',pictos.reseau)
    yield job(icons,480,224,32,32,'Amis',pictos.amis)
    for j,row in enumerate(LIBELLES):
        for i,s in enumerate(row):
            if not s:continue
            for sel in (True,False):
                yield job(labels,i*64,32*j+(0 if sel else 96),64,32,('Sélection · ' if sel else 'Pad · ')+s,application(s,sel))
    yield job(labels,0,192,64,32,'T Trove',application('T Trove',False))
    yield job(labels,0,224,64,32,'T Trove · actif',application('T Trove',True))
    yield job(HEADER,0,0,128,19,'En-tête · Yo-kai Pad',titre)
    for i in range(4):yield job(HEADER,i*18,24,18,16,'Page '+str(i),page(i))
    for x,c in ((228,'L'),(240,'R')):
        for active in (False,True):yield job(HEADER,x,11*int(active),12,11,c+(' actif' if active else ' repos'),epaule(c,active))
    for x,y,size,kind in [(0,40,66,'or'),(68,40,57,'normal'),(128,48,36,'vide')]:
        yield job(HEADER,x,y,size,size,'Support · '+kind,disque(kind))
    yield job(buttons,0,0,16,21,'Flèche de page',fleche)
    for i,c in enumerate('AYX'):yield job(buttons,160+i*16,224,16,16,'Bouton '+c,keycap(c,i))
    yield job(buttons,160,240,48,16,'Bouton B et flèche',retour)
    for i in range(6):yield job(buttons,0,24+32*i,24,32,'Coque '+str(i+1),fond(i))
    for x,y,w,label,box in [(82,136,52,'Back',(6.3,3.27,38.17,11.43)),
        (26,0,54,'Select',(5.3,3.14,43.4,11.56)),(136,60,72,'Move',(10.1,3.02,44.82,11.8)),
        (208,78,64,'Switch',(5.9,3.13,52.95,11.85))]:
        yield job(buttons,x,y,w,18,'Bouton · '+label,badge(Art(w,18),[(label,box)]))

def monnaie(c):
    from drawing import grow
    t=Art(12,16,24)
    w=6.75 if c=='1' else (8.37 if c in '235' else 9.18)
    body=mask(t,c,(5.91-w/2,1.35,w,12.95),wave=.4)
    t.paint(grow(body,.84*t.k),K)
    t.paint(grow(body,.3*t.k),(143,82,16))
    t.paint(body,t.grad(((255,245,133),(248,159,9)),1.35,11))
    light=np.clip((np.arange(t.size[1])/t.k-10.14)/3.43,0,1)
    bright=Image.fromarray(np.rint(255*light).astype('uint8')[:,None]).resize(t.size,Image.Resampling.NEAREST)
    t.paint(ImageChops.multiply(body,bright),(255,255,194))
    return t

def cents():
    t=Art(6,16)
    t.dot(3,12.71,2.52,K)
    t.dot(3,12.7,1.84,t.grad(((255,174,11),(255,244,154)),11.3,14))
    return t

def symbole(t,rect,skew=0.):
    """The sign of BBQ has a bar on the B axis and four openings."""
    x,y,w,h=rect
    m=t.mask()
    d=ImageDraw.Draw(m)
    from letters import paths
    for fill,line in [
        (255,'M3 0 L54 0 C79 0 94 9 94 26 Q94 41 78 46 C112 54 110 100 59 100 L3 100'),
        (0,'M24 19 L54 19 C77 19 77 40 54 40 L24 40 M24 58 L59 58 C83 58 83 80 57 80 L24 80'),
        (255,'M42 -9 L55 -9 L55 109 L42 109')]:
        for poly in paths(line):
            d.polygon([(round((x+w*u*.01+skew*h*(.5-v*.01))*t.k-.5),round((y+h*v*.01)*t.k-.5))for u,v in poly],fill=fill)
    return m

def devise():
    from drawing import grow
    t=Art(16,16,24)
    m=symbole(t,(2.86,2.2,10.06,11.38))
    t.paint(grow(m,.73*t.k),(36,17,21))
    t.paint(m,t.grad(((255,244,122),(250,169,17)),2,10))
    t.paint(ImageChops.multiply(m,Image.fromarray(np.rint(255*np.clip((np.arange(t.size[1])/t.k-10.44)/3.25,0,1)).astype('uint8')[:,None]).resize(t.size,Image.Resampling.NEAREST)),(255,255,202))
    return t

def balance():
    t=Art(104,16)
    t.path('M8.64 .02 L104 1.85 L104 15.8 L0 11.99',(45,37,37,136))
    t.path('M5.12 5.13 Q52 5.84 104 6.95 L104 15.75 L0 11.99',(45,37,37,253))
    return t

def economie(job):
    for i in range(10):
        yield job(WALLET,i*12,0,12,16,'Montant · '+str(i),monnaie(str(i)))
    yield job(WALLET,130,0,6,16,'Décimale',cents)
    yield job(WALLET,79,208,16,16,'Symbole de la devise',devise)
    yield job(WALLET,96,152,104,16,'Fonds du solde',balance)

def fantomes():
    t=Art(128,128,12)
    # The two diagonal marks scroll across the Foldout and the Pad.
    path=('M16 3 C22 11 2.45 10.77 9.18 19.58 Q13.26 23.41 8.29 26.83 '
          'C-6.24 36.72 .45 56.87 15.92 56.87 C34.77 56.88 38.53 33.25 21.51 32.27 '
          'C7.19 31.52 8.73 49.53 17.91 46.5 C24.3 44.16 20.21 38.29 16.61 38.16 '
          'C27.38 35.59 25.73 49.84 16.37 49.34 C2.63 48.35 7.33 22.97 27.32 31.16 '
          'C25.9 24.79 14.19 20.79 17.67 15.76 Q25.22 8.22 16 3')
    for pos in [(79,0),(15,64)]:t.path(path,(255,255,255,68),at=pos)
    return t

def etoiles():
    t=Art(64,64,16)
    t.path('M16 .4 L31.6 16 L16 31.6 L.4 16',(245,187,22,51))
    star=('M0 -10 L3.55 -3.64 L10 -2.63 L5.65 2.24 L6.54 9 L0 5.86 '
          'L-6.54 9 L-5.65 2.24 L-10 -2.63 L-3.55 -3.64')
    hole=t.path(star,(245,187,22,51),at=(16,16),scale=(1.03,1.03))
    t.image.putalpha(ImageChops.subtract(t.image.getchannel('A'),hole))
    for pos,c in [((48,16),W),((16,48),(173,33,215)),((48,48),(45,128,255))]:
        t.path(star,(*c,51),at=pos)
    for x,y in [(0,0),(0,64),(64,0),(64,64),(32,32),(32,0),(0,32),(64,32),(32,64)]:
        t.path('M0 -7 Q.72 -.95 7 0 Q.85 1.07 0 7 Q-.92 1.12 -7 0 Q-.94 -.91 0 -7',(2,53,155,51),at=(x,y))
    return t

def bandeau():
    t=Art(128,24,16)
    t.path('M0 0 L128 0 L128 16 Q71.7 16 0 23.81',(42,34,34))
    return t

def bandeau_bleu(droite):
    w,h=(120,15) if droite else (40,16)
    x,y=np.meshgrid((np.arange(w*4)+.5)/4,(np.arange(h*4)+.5)/4)
    if droite:
        def point(u,v):
            return np.hypot((x-u+4)%8-4,(y-v+4)%8-4)
        dots=np.clip(.5+(2.11-np.minimum(point(4,2),point(0,6)))*3.2,0.,1.)
        fade=np.clip((60.-x)/32.,0,1)
        alpha=fade+dots*(np.clip((101-x)/46,0.,1)-fade)
        lim=12.4-.012*x
        bande=np.minimum(np.clip((46-x)/32,0,1),np.clip(.5+(14.46-.042*x-y)*4,0,1))
    else:
        alpha=np.ones_like(x)
        lim=12.31-.011*x
        bande=np.clip(.5+(15.92-.037*x-y)*4,0,1)
    blue=np.clip(.5+4*(lim-y),0,1)
    colors=np.array([43,125,255])*blue[:,:,None]+255*(1-blue[:,:,None])
    result=np.empty((*x.shape,4),dtype='uint8')
    result[:,:,:3]=np.rint(colors)
    result[:,:,3]=np.rint(255*(blue*alpha+(1-blue)*bande))
    return result

def decor(job):
    yield job('667bd3c01d5e3a4e',0,0,128,128,'Motif animé · esprits',fantomes)
    yield job('2382b54621986309',0,0,64,64,'Motif animé · étoiles',etoiles)
    header='78a49397a3ec131c'
    yield job(header,0,0,128,24,'Bandeau · cadre',bandeau)
    yield job(header,0,32,120,15,'Bandeau · dégradé',bandeau_bleu(True))
    yield job(header,0,48,40,16,'Bandeau · blanc',bandeau_bleu(False))
    for y,title in [(192,'Music'),(212,'Menu')]:
        yield job('ad16fb92dbf73ab0',384,y,60,20,'Musique · '+title,
            badge(Art(60,20),[(title,(3.18,3.52,50.13,12.41))],rim=1.53))

# Rectangles of the common English controls. Some columns contain
# illustrations behind the text, which require separate reconstruction.
# The other cells are independent even where the white rim touches the edge.
CONTEXT=(
 (26,54,[(18,18,'Next',35),(36,18,'OK',25),(54,18,'Play',35),(72,18,'Action',47.10),
         (90,18,'Request',44),(108,18,'Equip',43),(126,18,'Use',25.3),(144,18,'Nav.',34.5),
         (162,18,'Story',40.02),(180,18,'Look',36.2),(198,18,'Shoot',41.3)]),
 (82,52,[(46,18,'Dream',45.3),(64,18,'Dream 2',45.5),(82,18,'Normal',45.47),(100,18,'Bio',24.52),
         (118,18,'Dream 3',45.6),(154,18,'Block',41.28),(172,18,'Remove',42.33),
         (190,18,'Open',41.26),(208,18,'Swap',32.45)]),
 (136,72,[(0,18,'Sort',28.43),(24,18,'Listen',45.29),(42,18,'BFFs',32.05),
          (78,18,'Nickname',51.28),(96,18,'Remove',51.25),(114,18,'Recipe',50.87),(132,18,'Reset',43.46),
          (150,18,'Search',48.21),(192,18,'Stop',34.74)]),
 (208,64,[(102,18,'Refresh List',53.21),(172,18,'Complete!',51.82)]),
 (272,64,[(32,18,'Disconnect',55.08),(52,18,'Spin!',35.64),(70,18,'Charge',45.38),
          (88,18,'Release',46.35),(112,18,'Ring',36.57),(130,21,'Members',50.68),
          (152,18,'Quit',32.57),(172,18,'RANDOM',48.92)]),
 (336,72,[(52,18,'Accept',53.7)]),
 (434,54,[(0,18,'Bark!',38.48),(18,18,'Menu',41.77),(36,18,'Place',44.05)]),
 (434,48,[(54,18,'Stop',34.86),(98,20,'Press',36.28)]),
 (336,96,[(6,18,'Remove from Team',84.27)]),
 (376,136,[(238,18,'About Transferring Data',127.21)]),
)

def ponctuation(s):
    t=Art(52,18 if s=='?' else 26)
    if s=='?':
        m=t.path('M22.16 4.12 C25.27 1.97 30.22 3.36 30.42 6.95 C30.42 9.02 28.85 10.48 26.77 10.89 L24.97 9.42 Q27.36 7.68 26.65 6.41 Q26.11 5.57 23.78 6.38',W)
        m=ImageChops.lighter(m,t.dot(25.47,12.88,1.79,W))
        from drawing import grow
        t.paint(grow(m,1.51*t.k),BLANC)
        t.paint(m,CHARBON)
    else:
        t.path('M21.91 16.06 L24.14 5.93 Q24.66 3.98 26.56 4.16 L30.76 4.16 Q33.71 4.25 31.52 8.08 L27.34 16.27',t.grad(((233,40,4),(255,114,90)),7,15),K,.79)
        t.oval(18.64,15.92,9.37,7.63,t.grad(((252,120,99),(255,226,214)),16,23),K,.8)
        t.ink('M21.67 21.67 Q24.35 22.09 25.76 19.8',(255,235,222),.57)
    return t

def controles(job,buttons):
    for x,w,entries in CONTEXT:
        for y,h,label,ink in entries:
            size=11.46 if h==18 else 12.35
            if label in ('Dream 2','Dream 3','Remove from Team','Refresh List','About Transferring Data'):
                size=10.72
            t=Art(w,h,12)
            box=((w-ink)*.5-.26,(h-size)*.5-.12,ink,size)
            yield job(buttons,x,y,w,h,'Commande · '+label,badge(t,[(label,box)],rim=1.47))
    t=Art(72,24,12)
    yield job(buttons,136,168,72,24,'Commande · Search Criteria',
              badge(t,[('Search',(15.9,2.38,40.5,8.52)),('Criteria',(13.16,12.39,45.68,8.54))],rim=1.33))
    yield job(buttons,82,0,52,18,'Question',ponctuation('?'))
    yield job(buttons,82,19,52,26,'Exclamation',ponctuation('!'))
