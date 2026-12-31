"""Drawings of the combat controls and tactile instructions of the game provided. The fighting frame reads its four tabs in opposite directions. We work in coordinates of the board, before placing the buttons."""
from functools import partial
from PIL import Image,ImageChops
from drawing import Art,grow
from stamps import mask,CHARBON,BLANC
from pictograms import W,K

COMBAT='e0a19bcd9134d166'
PURGE='1242bd764cf6bd75'
CHARGE='7ebea3b3af44c633'
IMPACT='c9cf23302b59d8ba'
RED=(186,1,39)
BLUE=(3,133,244)

def tourner(t,src,cx,cy,sign):
    # A reference to the text sampled by Fusion peaks, in texels.
    a=.442
    b=sign*.897
    assert t.k==src.k
    tr=(a,b,(src.w*.5-a*cx-b*cy)*t.k,-b,a,(src.h*.5+b*cx-a*cy)*t.k)
    t.image.alpha_composite(src.image.transform(t.size,Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC))

def blason(t,i):
    # A flame, a bottle, the three volutes and the head of a pin.
    if i==0:
        t.path('M7 17 C3 24 11 25 21 25 C28 25 34 27 38 32 C30 28 10 39 28 54 C6 53 12 38 1 36 Q5 34 12 37 C4 32 -2 26 7 17',(189,11,26,202))
        t.ink('M38 40 C28 39 30 47 34 46 C40 43 33 34 27 40 C20 47 25 54 34 55',(182,10,30,192),2.37)
    elif i==1:
        t.path('M119 45 L126 50 L122 55 L121 55 Q121 59 119 61 L107 77 Q105 80 101 77 L92 71 Q89 68 91 65 L105 48 Q109 44 112 46 L114 46 L115 43',(11,52,159,187))
        t.ink('M102 55 L116 65 M93 67 L106 76 M111 47 L122 55',(133,190,255,170),.94)
    elif i==2:
        t.ink('M25 168 C14 163 11 176 18 178 C26 181 28 170 21 173 M17 182 C12 188 13 193 18 193 C24 194 29 187 21 186 Q17 188 20 189 M2 171 C10 171 6 160 1 162 M1 178 C10 179 12 170 11 166',(79,15,158,192),3.7)
    else:
        t.ink('M108 153 L98 169',(7,87,9,167),4.6)
        t.dot(111,141,14.4,(12,107,6,211))
        t.oval(106.6,130.3,7.63,4.7,(152,237,137,162))

def boutons(labels=None):
    t=Art(128,220,12)
    tabs=[
        ('Soultimate',35,50,-1,83.5,15.2,(194,5,39),(245,52,44),(255,114,141),(255,186,189),(154,1,34)),
        ('Item',93,51,-1,50.7,15.75,(6,40,158),(38,100,178),(64,187,255),(150,229,255),(6,29,143)),
        ('Purify',34,165,1,67,17.89,(65,16,197),(108,28,229),(164,118,255),(224,187,255),(69,12,150)),
        ('Target',92,161,1,69.5,17.86,(14,87,1),(24,166,10),(101,226,39),(191,254,175),(11,70,2))]
    for i,(name,cx,cy,sign,width,height,edge,low,high,light,dark) in enumerate(tabs):
        if labels:
            name=labels[i]
            width=min(86.7,23+len(name)*7.57)
            if name.startswith('Â'):height=14.9
        a,b=((128,-1) if i%2 else (0,1))
        d,e=[(0,1),(104,-1),(216,-1),(112,1)][i]
        def cont(path,paint):
            t.path(path,paint,at=(a,d),scale=(b,e))
        cont('M0 2 L66 2 L74 10 L29 102 L0 102',edge)
        cont('M0 4 L64.8 4 L70.6 10.1 L27 99.7 L0 99.7',t.grad((high,low),d+4*e,d+54*e))
        cont('M0 6 L63.7 6 L67.9 10.5 L25.3 97.4 L0 97.4',edge)
        cont('M0 8 L62 8 L65 11.8 L23.9 95.1 L0 95.1',t.grad((high,low),d+93*e,d+10*e))
        t.path('M0 8 L62 8 L65 11.8 L24 95 M0 95 L24 95',None,light,.98,at=(a,d),scale=(b,e))
        blason(t,i)
        slot=Art(104,32,t.k)
        m=mask(slot,name,(52-.5*width,15.67-height*.5,width,height),.093,wave=.67)
        stem=grow(m,2.38*t.k)
        slot.paint(stem,dark,(.04,.68))
        slot.paint(stem,dark)
        slot.paint(m,BLANC)
        tourner(t,slot,cx,cy,sign)
    return t

def brilliant(t,a,b,c,lo,hi):
    mid=(lo+hi)/2
    g=t.grad((a,b),lo,mid)
    p=round(mid*t.k)
    g.paste(t.grad((b,c),mid,hi).crop((0,p,t.size[0],t.size[1])),(0,p))
    return g

def label(title,w,h,bounds,rim=2.93,style='gesture'):
    t=Art(w,h,12)
    dy=bounds[1]
    end=dy+bounds[3]
    words=mask(t,title,bounds,.081,skew=(.193 if style not in ('back','start','prep') else 0),wave=.77)
    border=grow(words,t.k*rim)
    ink=W
    edge=(33,25,32)
    if style=='gesture':
        t.paint(border,RED,(1.86,2.93))
    elif style in ('charge','lucky','pure'):
        edge=(14,11,16)
        t.paint(border,(4,42,225) if style=='charge' else (11,192,241),(1.6,2.81))
        if style=='charge':
            ink=brilliant(t,(255,250,101),(255,253,23),(255,177,7),dy,end)
        elif style=='lucky':
            ink=brilliant(t,(235,65,21),(255,252,4),(247,57,14),dy,end-1.6)
            t.paint(border,edge,(0,.6))
        else:
            ink=t.grad((W,(113,226,255)),dy+7,end)
    elif style in ('start','prep'):
        edge=(166,68,6) if style=='start' else (8,79,156)
        ink=t.grad((W,(255,234,216) if style=='start' else (210,240,255)),dy+6,end)
        t.paint(border,edge,(.09,.47))
    elif style=='back':edge,ink=BLANC,(24,19,21)
    t.paint(border,edge)
    t.paint(words,ink)
    return t

def xp(texte='EXP Gained'):
    t=Art(120,24,16)
    m=ImageChops.lighter(mask(t,texte,(4.95,4.87,73.43,13.63),.094,skew=.104),mask(t,'!',(107,4.3,7.2,14.4),.15,skew=.13))
    s=Art(120,24,16)
    s.ink('M85.2 12.33 L98.4 12.33 M91.8 5.96 L91.8 18.29',W,3.54)
    m=ImageChops.lighter(m,s.image.getchannel('A'))
    t.paint(grow(m,1.48*t.k),(38,21,17),(.07,.1))
    t.paint(m,t.grad(((241,104,13),(255,236,206)),5.12,18.3))
    return t

def stop(i,texte=None):
    depth=(4,4,0,0)[i]
    height=36+depth
    t=Art(132,height,10)
    haut,mi,bas,base,contour=[
        ((244,60,25),(213,18,3),(251,96,23),(126,16,6),(137,14,9)),
        ((252,82,28),(231,41,12),(255,134,36),(125,22,9),(146,15,2)),
        ((255,167,4),(255,205,20),(255,133,2),(177,55,14),(215,67,0)),
        ((105,37,22),(77,8,6),(105,30,18),(41,2,8),(53,4,6))][i]
    fonce=(56,3,10) if i!=2 else (149,52,5)
    t.box(.61,1.15,130.9,height-1.69,17.42,base,fonce,.95)
    t.box(.99,.31,130,34.63,17.1,brilliant(t,haut,mi,bas,1,33),contour,.78)
    t.box(2.4,.51,127,32.61,16.3,None,t.grad(((255,216,162,210),(255,109,14,149)),1,30) if i!=3 else (117,52,30),1.25)
    t.path('M3 16.37 Q6.5 .75 19 .75 L112 .75 Q126 .7 129 16.37',t.grad(((254,249,245,65),(255,249,234,20)),.6,16.37) if i!=3 else (255,240,237,19))
    m=mask(t,texte or 'Stop!',(18.9,7.27,94.2,20.86) if texte else (31.87,6.32,68.72,22.69),.093,wave=.93)
    t.paint(grow(m,2*t.k),contour,(.09,.44))
    t.paint(m,brilliant(t,W,(255,233,212),W,6,26) if i!=3 else (128,92,85))
    return t

def commandes(job):
    yield job(COMBAT,0,0,128,220,'onglets-de-combat',boutons)
    for x,y,w,h,nom,rec,r,s in [
        (312,128,48,16,'Quit',(4.66,2.67,38.39,11.02),1.47,'back'),
        (312,144,48,16,'Back',(3.53,2.62,41.08,11.13),1.5,'back'),
        (232,217,160,38,'Start Battle',(5.13,7.96,149.01,24.5),2.65,'start'),
        (392,217,120,35,'Preparation',(9.83,6.75,99.43,23.41),2.36,'prep')]:
        yield job(COMBAT,x,y,w,h,'combat-'+nom,partial(label,nom,w,h,rec,r,s))
    for key,cmds in [(PURGE,[
        (0,128,124,38,'Pop!',(19.9,4.8,84,25.9)),
        (128,128,124,38,'Peel!',(16.74,4.9,90.89,25.43)),
        (0,166,124,42,'Slice!',(14.86,8.35,93.62,26.01)),
        (128,166,124,42,'Spin!',(16.09,4.45,91.17,27.44)),
        (384,216,124,38,'Rub!',(18.91,4.81,86.18,25.54))]),(CHARGE,[
        (0,128,124,38,'Connect!',(6.91,5.25,109.26,24.95)),
        (128,128,124,38,'Tap!',(24.4,4.26,76.66,26.72)),
        (0,166,124,42,'Match!',(9.85,5.33,103.07,25.4)),
        (128,166,124,42,'Spin!',(16.09,4.45,91.17,27.44))])]:
        for x,y,w,h,nom,rec in cmds:
            yield job(key,x,y,w,h,('purification-' if key==PURGE else 'charge-')+nom,partial(label,nom,w,h,rec))
    for x,y,w,h,nom,rec,r,s in [
        (168,102,64,24,'Level',(5.02,4.32,55.25,14.57),2.16,'level'),
        (368,0,30,32,'1',(9,4.91,11.58,20.86),2.54,'level'),
        (368,32,30,32,'2',(5.02,5.07,17.61,20.94),2.54,'level'),
        (368,64,30,32,'3',(5.27,5.33,17.96,21.21),2.54,'level'),
        (0,216,207,40,'Purified!',(27.18,5.92,163.96,25.83),3.12,'pure'),
        (208,216,176,40,'Super Lucky!',(16.92,6.95,150.88,25.23),2.98,'lucky'),
        (0,216,216,40,'CHARGED!',(8.42,6.93,198.8,24.73),3.06,'charge')]:
        sheet=CHARGE if s=='charge' else PURGE
        yield job(sheet,x,y,w,h,'technique-'+nom,partial(label,nom,w,h,rec,r,s))
    yield job(PURGE,382,190,120,24,'experience-gagnee',xp)
    for i,(y,h) in enumerate([(40,40),(80,40),(120,36),(156,36)]):
        yield job(CHARGE,276,y,132,h,'arret-'+str(i),partial(stop,i))

def stylet(texte=None):
    t=Art(88,68,12)
    t.path('M20.94 65.01 L24.37 58.73 L62.42 20.48 L66.53 24.12 L28.11 62.34 L22.04 65.69 Q20.62 66.04 20.94 65.01',(102,82,83),(24,17,20),1.81)
    t.path('M24.78 59.08 L58.51 25.11 L61.82 27.93 L27.34 61.6',(255,254,232),K,.63)
    t.ink('M26.62 59.67 L59.35 26.48',W,1.53)
    pen=ImageChops.lighter(mask(t,'Grab',(5.46,4.29,36.69,13.63),.081,.093,.88),
                           mask(t,'Your',(48.38,4.76,31.35,13.46),.091,.082,.83))
    m=ImageChops.lighter(pen,mask(t,'Stylus!',(5.33,22.94,48.28,16.05),.091,.121,.77))
    if texte:
        a,b=texte.split('/')
        m=ImageChops.lighter(mask(t,a,(5.22,4.52,76.8,13.8),.085,.087,.7),
                             mask(t,b,(5.33,22.94,48.28,15.77),.082,.103,.66))
    t.paint(grow(m,2.01*t.k),(26,16,24),(.22,.34))
    t.paint(m,(255,239,57))
    return t.result()[::-1,::-1].copy()

def ame(texte='Soultimate'):
    t=Art(66,104,12)
    w=Art(110,32,12)
    m=mask(w,texte,(7,7.44,96.34,16.91),.082,wave=.62)
    w.paint(grow(m,2.30*w.k),(100,4,9))
    w.paint(m,W)
    tourner(t,w,32.49,51.3,-1)
    return t

def degats(row):
    t=Art(190,21,16)
    top,mi,bas,dark=[
        ((213,3,33),(255,84,86),(254,202,162),(75,6,9)),
        ((247,113,5),(255,170,57),(255,218,191),(58,29,25)),
        ((162,255,213),(39,251,173),(0,195,114),(15,72,48)),
        ][row]
    bg=t.grad((top,mi),2,9)
    bg.paste(t.grad(((198,255,223) if row==2 else (255,187,172) if row==0 else (255,215,155),bas),10,18).crop((0,t.k*10,t.size[0],t.size[1])),(0,t.k*10))
    for i in range(10):
        w=(12.61,7.61,11.38,11.89,12.67,11.78,12.01,12.01,12.32,12.31)[i]
        m=mask(t,str(i),(19*i+9.49-.5*w,2.91,w,14.84),skew=.145,wave=.12)
        t.paint(grow(m,1.81*t.k),dark,(.08,.38))
        t.paint(m,bg)
    return t

def effet(w,h,text,colours,rec,rim=1.83,skew=.139):
    t=Art(w,h,16)
    if text.endswith('...'):
        x,y,a,b=rec
        m=mask(t,text[:-3],(x,y,a-9.78,b),.076,skew,.61)
        tick=Art(w,h,16)
        for i in range(3):tick.dot(x+a-8.39+3.46*i,y+b*.755,1.26,W)
        m=ImageChops.lighter(m,tick.image.getchannel('A'))
    else:m=mask(t,text,rec,.076,skew,.61)
    if len(colours)==2:ink=t.grad(colours,rec[1],rec[1]+rec[3])
    else:ink=brilliant(t,*colours,rec[1],rec[1]+rec[3])
    t.paint(grow(m,t.k*rim),(24,14,24),(.05,.46))
    t.paint(m,ink)
    return t

def allie(ami,texte=None):
    t=Art(72,15,12)
    t.box(0,.29,72,14.07,0,(44,163,231) if ami else (219,43,50))
    m=mask(t,texte or ('On Friend' if ami else 'On Foe'),(6.33 if ami or texte else 9.79,1.42,59.04 if ami or texte else 52.22,10.66),wave=.77)
    t.paint(m,W)
    return t

def details(job):
    # The grey trail of this animation occupies another cell that
    # Intrudes on the stylus box. Leave both angles intact.
    p=stylet()
    for x,y,w,h in [(320,60,56,20),(300,80,76,24),(288,104,88,24)]:
        u,v=(x-288)*4,(y-60)*4
        yield job(COMBAT,x,y,w,h,'stylet-'+str(y),p[v:v+4*h,u:u+w*4])
    yield job(CHARGE,168,0,66,104,'titre-de-charge',ame)
    for i in range(3):
        yield job(IMPACT,0,21*i,190,21,'valeurs-'+str(i),partial(degats,i))
    for x,y,w,h,title,colors,rec,r,s in [
        (128,64,64,20,'Inspirited',((77,17,113),(201,134,208),(255,236,255)),(7.71,2.7,48.96,14.86),1.57,.087),
        (128,84,64,20,'Inspirited',((171,112,3),(249,192,42),(255,250,169)),(7.71,2.7,48.96,14.86),1.57,.087),
        (0,104,80,20,'Combo!',((208,38,5),(255,166,135),W),(7.22,2.74,63.42,12.85),1.97,.16),
        (80,104,64,21,'Loafing...',((255,204,217),(255,129,172),(214,29,89)),(4.52,2.34,53.35,14.5),1.72,.126),
        (144,104,64,20,'Guard',((238,255,255),(123,228,251),(18,139,203)),(8.27,2.41,46.84,13.73),1.82,.122),
        (0,176,64,24,'Miss!',((145,106,210),(196,186,238),W),(11.58,3.8,43.04,16.15),1.85,.115),
        (64,176,93,24,'Cancel!',((219,4,4),(255,116,132),(248,185,158)),(8.71,2.89,77.18,16.28),1.93,.138),
        (174,176,71,24,'Nice!',((255,178,4),(255,249,121),(255,180,4)),(5.43,3.43,58.08,16.43),1.95,.139)]:
        yield job(IMPACT,x,y,w,h,'bataille-'+str(y)+'-'+title,partial(effet,w,h,title,colors,rec,r,s))
    for x,ami in [(0,True),(80,False)]:
        yield job(IMPACT,x,201,72,15,'camp-'+str(x),partial(allie,ami))
