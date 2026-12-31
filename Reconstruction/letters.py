"""Traced from the game's Latin glyphs in coordinates specific to each FNTC01 cell. Both fonts retain their advances, shapes, channel masks and height above the base line. Texts come from the engine."""
from pathlib import Path
import math, struct, unicodedata, re
from PIL import Image,ImageDraw
import numpy as np
from locations import tables

# Axes of rounded alphabet traits, in hundredths of the ink box.
# M moves the feather, L tracks a line, Q and C draw Béziers.
O="M50 0 C19 0 0 21 0 50 C0 79 19 100 50 100 C81 100 100 79 100 50 C100 21 81 0 50 0"
C="M100 22 C92 9 78 0 54 0 C22 0 0 20 0 50 C0 80 22 100 54 100 C78 100 93 91 100 78"
S="M97 19 C93 7 76 0 51 0 C23 0 4 9 4 25 C4 40 25 44 52 49 C81 54 100 59 100 75 C100 91 80 100 51 100 C25 100 6 93 0 77"
LIGNE="M0 50 L100 50"
TRACES={
 'A':"M0 100 L46 5 Q50 -5 54 5 L100 100 M12 71 L88 71",
 'B':"M0 50 L62 50 C85 50 95 39 95 25 C95 9 81 0 59 0 L6 0 Q0 0 0 6 L0 94 Q0 100 6 100 L64 100 C89 100 100 90 100 75 C100 60 86 50 62 50",
 'C':C,
 'D':"M0 6 Q0 0 7 0 L41 0 C79 0 100 20 100 50 C100 80 79 100 41 100 L7 100 Q0 100 0 94 L0 6",
 'E':"M100 0 L6 0 Q0 0 0 6 L0 94 Q0 100 6 100 L100 100 M0 49 L91 49",
 'F':"M100 0 L6 0 Q0 0 0 6 L0 100 M0 49 L91 49",
 'G':"M95 22 C86 8 73 0 51 0 C22 0 0 20 0 50 C0 80 22 100 51 100 C83 100 100 81 100 57 Q100 54 96 54 L56 54",
 'H':"M0 0 L0 100 M100 0 L100 100 M0 49 L100 49",
 'I':"M50 0 L50 100",
 'J':"M100 0 L100 68 C100 90 82 100 52 100 C25 100 6 92 0 76",
 'K':"M0 0 L0 100 M100 0 L2 51 L100 100",
 'L':"M0 0 L0 94 Q0 100 6 100 L100 100",
 'M':"M0 100 L0 5 Q0 -5 5 5 L46 95 Q50 105 54 95 L95 5 Q100 -5 100 5 L100 100",
 'N':"M0 100 L0 4 Q0 -4 5 3 L95 97 Q100 104 100 96 L100 0",
 'O':O,
 'P':"M0 100 L0 6 Q0 0 7 0 L59 0 C87 0 100 10 100 28 C100 46 87 56 59 56 L0 56",
 'Q':O+" M55 94 L100 107",
 'R':"M0 100 L0 6 Q0 0 7 0 L60 0 C83 0 97 9 97 25 C97 41 83 51 61 51 L0 51 M60 51 Q81 51 89 78 L100 100",
 'S':S,
 'T':"M0 0 L100 0 M50 0 L50 100",
 'U':"M0 0 L0 64 C0 87 21 100 50 100 C79 100 100 87 100 64 L100 0",
 'V':"M0 0 L46 95 Q50 105 54 95 L100 0",
 'W':"M0 0 L22 95 Q24 105 27 95 L48 6 Q50 -5 52 6 L73 95 Q76 105 78 95 L100 0",
 'X':"M0 0 L100 100 M100 0 L0 100",
 'Y':"M0 0 L50 59 L100 0 M50 59 L50 100",
 'Z':"M0 0 L95 0 Q104 0 97 6 L3 94 Q-4 100 5 100 L100 100",
 'a':"M5 18 C16 6 31 0 53 0 C77 0 94 9 94 27 L94 79 Q94 95 100 100 M94 28 C94 41 70 42 45 45 C19 48 0 55 0 74 C0 92 17 100 38 100 C63 100 82 91 94 78",
 'b':"M0 0 L0 100 M0 64 C0 42 20 27 49 27 C80 27 100 42 100 64 C100 86 80 100 49 100 C20 100 0 85 0 64",
 'c':C,
 'd':"M100 0 L100 100 M100 64 C100 42 80 27 51 27 C20 27 0 42 0 64 C0 86 20 100 51 100 C80 100 100 85 100 64",
 'e':"M2 50 L97 50 Q100 50 100 46 C98 20 79 0 51 0 C20 0 0 20 0 50 C0 79 20 100 52 100 C73 100 88 93 98 80",
 'f':"M100 1 C61 -3 39 4 39 21 L39 100 M0 29 L95 29",
 'g':"M100 0 L100 72 C100 93 77 100 47 100 C29 100 14 97 6 93 M100 36 C100 14 80 0 51 0 C20 0 0 14 0 36 C0 59 20 72 51 72 C80 72 100 59 100 36",
 'h':"M0 0 L0 100 M0 53 C3 36 23 27 48 27 C82 27 100 38 100 57 L100 100",
 'i':"M50 0 M50 28 L50 100",
 'j':"M100 0 M100 24 L100 83 Q100 99 0 100",
 'k':"M0 0 L0 100 M100 27 L1 62 L100 100",
 'l':"M50 0 L50 100",
 'm':"M0 0 L0 100 M0 32 C0 12 11 0 25 0 C42 0 50 14 50 35 L50 100 M50 32 C50 12 61 0 75 0 C91 0 100 13 100 35 L100 100",
 'n':"M0 0 L0 100 M0 34 C4 13 23 0 48 0 C82 0 100 15 100 42 L100 100",
 'o':O,
 'p':"M0 0 L0 100 M0 36 C0 14 20 0 49 0 C80 0 100 14 100 36 C100 59 80 72 49 72 C20 72 0 59 0 36",
 'q':"M100 0 L100 100 M100 36 C100 14 80 0 51 0 C20 0 0 14 0 36 C0 59 20 72 51 72 C80 72 100 59 100 36",
 'r':"M0 0 L0 100 M0 36 C10 12 39 -1 100 1",
 's':S,
 't':"M42 0 L42 84 Q42 104 100 99 M0 26 L95 26",
 'u':"M100 0 L100 100 M100 64 C94 87 76 100 50 100 C18 100 0 86 0 59 L0 0",
 'v':"M0 0 L46 95 Q50 105 54 95 L100 0",
 'w':"M0 0 L22 95 Q24 105 27 95 L48 6 Q50 -5 52 6 L73 95 Q76 105 78 95 L100 0",
 'x':"M0 0 L100 100 M100 0 L0 100",
 'y':"M0 0 L50 77 M100 0 L48 81 C39 95 32 102 13 99",
 'z':"M0 0 L95 0 Q104 0 97 6 L3 94 Q-4 100 5 100 L100 100",
 '0':O,'1':"M0 13 L88 1 Q100 -1 100 3 L100 100",
 '2':"M0 25 C7 9 23 0 49 0 C80 0 97 10 97 27 C97 45 80 51 59 59 C20 74 1 82 0 96 Q0 100 4 100 L100 100",
 '3':"M0 17 C9 6 28 0 49 0 C77 0 93 9 93 24 C93 38 78 47 49 48 C81 48 100 58 100 74 C100 91 79 100 49 100 C22 100 5 92 0 80",
 '4':"M78 100 L78 5 Q78 -4 71 4 L3 68 Q-3 74 6 74 L100 74",
 '5':"M89 0 L21 0 Q16 0 15 5 L9 42 Q9 46 15 44 C31 39 42 38 55 38 C82 38 100 49 100 68 C100 88 78 100 50 100 C28 100 9 92 0 79",
 '6':"M93 12 C79 3 65 0 52 0 C21 0 0 17 0 53 C0 84 19 100 53 100 C80 100 100 88 100 70 C100 52 81 40 53 40 C26 40 5 50 2 65",
 '7':"M0 0 L96 0 Q102 0 97 6 C69 35 43 67 34 100",
 '8':"M50 46 C78 46 94 37 94 23 C94 9 78 0 50 0 C22 0 6 9 6 23 C6 37 22 46 50 46 C16 46 0 57 0 73 C0 90 20 100 50 100 C80 100 100 90 100 73 C100 57 84 46 50 46",
 '9':"M7 88 C21 97 35 100 48 100 C79 100 100 83 100 47 C100 16 81 0 47 0 C20 0 0 12 0 30 C0 48 19 60 47 60 C74 60 95 50 98 35",
 '!':"M50 0 L50 65 M50 100",
 '?':"M0 17 C10 6 26 0 50 0 C79 0 100 9 100 25 C100 36 91 41 72 48 Q51 56 50 68 M50 100",
 '.':"M50 50", ',':"M84 0 Q92 42 0 100", ':':"M50 0 M50 100",
 '-':LIGNE, '+':LIGNE+" M50 0 L50 100",'=':"M0 0 L100 0 M0 100 L100 100",
 '/':"M100 0 L0 100",'(': "M100 0 C-33 25 -33 75 100 100",')':"M0 0 C133 25 133 75 0 100",
 '[':"M100 0 L0 0 L0 100 L100 100",']':"M0 0 L100 0 L100 100 L0 100",
 '<':"M100 0 L0 50 L100 100",'>':"M0 0 L100 50 L0 100",
 '&':"M100 100 L24 33 C4 14 24 0 45 0 C74 0 82 25 55 37 C23 50 0 55 0 75 C0 89 17 100 43 100 Q85 99 97 53",
 "'":"M75 0 Q82 47 13 100",
}

# The apostrophes, suspension points and menu symbols have
# The punctuation of the dialogues remains controlled by the game.
TRACES.update({
    '"':"M0 0 L0 94 M100 0 L100 94",
    '#':"M42 0 L10 100 M90 0 L58 100 M10 32 L100 32 M0 69 L90 69",
    '$':"M50 0 L50 100 M98 26 C92 3 3 3 6 30 C9 52 96 41 98 68 C100 97 6 98 0 74",
    '%':"M100 0 L0 100 M17 0 C-5 0 -5 40 17 40 C40 40 40 0 17 0 M83 60 C61 60 61 100 83 100 C105 100 105 60 83 60",
    '*':"M0 50 L100 50 M25 0 L75 100 M25 100 L75 0",
    ';':"M80 0 M90 71 Q80 91 0 100",
    '@':"M72 25 L61 61 C58 80 96 76 100 48 C104 16 81 0 55 0 C21 0 0 25 0 53 C0 89 37 112 78 94 M66 43 C70 12 27 23 25 53 C23 81 58 76 63 55",
    '\\':"M0 0 L100 100",'^':"M0 100 L50 0 L100 100",'_':LIGNE,
    '{':"M100 0 Q38 1 36 15 L36 36 Q36 49 0 50 Q36 52 36 67 L36 86 Q36 99 100 100",
    '|':"M50 0 L50 100",'~':"M0 81 C27 -147 69 249 100 16",
    '¡':"M50 0 M50 32 L50 100",
    '¢':"M67 0 L34 100 M98 27 C72 -7 0 13 0 51 C0 92 74 105 100 74",
    '£':"M100 18 C93 -6 21 -10 19 18 C16 42 57 66 8 95 M1 98 C33 74 74 117 100 90 M0 55 L69 55",
    '¥':"M0 0 L50 49 L100 0 M50 49 L50 100 M2 49 L98 49 M2 72 L98 72",
    '°':O,'²':TRACES['2'],'³':TRACES['3'],
    '¿':"M100 84 C90 94 74 100 50 100 C20 100 0 91 0 76 C0 65 9 59 28 53 Q49 45 50 32 M50 0",
    'Æ':"M0 100 L46 7 Q51 0 56 0 L100 0 M13 70 L54 70 M54 0 L54 96 Q54 100 61 100 L100 100 M54 47 L95 47",
    'æ':"M3 19 C13 -7 46 -8 48 24 L48 78 C34 113 0 106 0 75 C0 42 42 54 48 28 M48 48 L99 48 C100 18 91 0 76 0 C59 0 48 19 48 50 C48 103 83 115 98 81",
    'Œ':"M53 51 C53 19 44 0 27 0 C9 0 0 19 0 51 C0 79 9 100 27 100 C44 100 53 81 53 51 M100 0 L53 0 L53 100 L100 100 M53 48 L96 48",
    'œ':"M51 51 C51 19 43 0 26 0 C9 0 0 19 0 51 C0 79 9 100 26 100 C43 100 51 81 51 51 M51 48 L100 48 C101 19 91 0 76 0 C59 0 51 19 51 50 C51 103 84 115 98 81",
    'ß':"M0 100 L0 24 C0 -9 76 -7 80 18 C84 34 71 42 38 44 C74 44 100 54 100 75 C100 94 79 100 39 96",
    '×':"M0 0 L100 100 M0 100 L100 0",
    'Ø':O+" M2 98 L98 2",'ø':O+" M2 98 L98 2",
    '…':"M0 50 M50 50 M100 50",
    '‐':LIGNE,'–':LIGNE,'—':LIGNE,'―':LIGNE,
    '«':"M52 0 L0 50 L52 100 M100 0 L48 50 L100 100",
    '»':"M48 0 L100 50 L48 100 M0 0 L52 50 L0 100",
    '€':"M100 15 C69 -14 12 0 12 51 C12 97 71 116 100 84 M0 37 L83 37 M0 63 L69 63",
    '←':"M0 50 L100 50 M18 0 L0 50 L18 100",
    '↑':"M50 0 L50 100 M0 18 L50 0 L100 18",
    '→':"M0 50 L100 50 M82 0 L100 50 L82 100",
    '↓':"M50 0 L50 100 M0 82 L50 100 L100 82",
    **{c:'M0 100 L97 0' for c in '‘’‚'},
    **{c:'M0 100 L30 0 M70 100 L100 0' for c in '“”„'},
})
ACCENTS='ÀÁÂÄÇÈÉÊËÌÍÎÏÑÒÓÔÖÙÚÛÜàáâäçèéêëìíîïñòóôöùúûü'
TRACES.update({c:TRACES[unicodedata.normalize('NFD',c)[0]] for c in ACCENTS})

def paths(code):
    fields=re.findall(r'[MLQC]|-?(?:\d+(?:\.\d*)?|\.\d+)',code)
    part=[]
    while fields:
        op=fields.pop(0)
        if op=='M':
            if part:yield part
            part=[]
        n={'M':2,'L':2,'Q':4,'C':6}[op]
        p=[float(i) for i in fields[:n]]
        del fields[:n]
        if n>2:
            x,y=part[-1]
            for i in range(1,21):
                t=i/21
                a=1-t
                if n==6:
                    point=(a*a*a*x+3*a*a*t*p[0]+3*a*t*t*p[2]+t*t*t*p[4],
                           a*a*a*y+3*a*a*t*p[1]+3*a*t*t*p[3]+t*t*t*p[5])
                else:point=(a*a*x+2*a*t*p[0]+t*t*p[2],a*a*y+2*a*t*p[1]+t*t*p[3])
                part.append(point)
        part.append(tuple(p[-2:]))
    if part:yield part

def stroke(image,parts,ink,radius):
    brush=ImageDraw.Draw(image)
    for poly in parts:
        r=radius*(1.12 if len(poly)==1 else 1.)
        ri=round(r)
        pts=[(round(x),round(y))for x,y in poly]
        if len(pts)>1:
            brush.line(pts,fill=ink,width=2*ri+1,joint='curve')
        for x,y in pts:
            brush.ellipse((x-ri,y-ri,x+ri,y+ri),fill=ink)

def limites(a):
    rows,cols=np.nonzero(a>=112)
    if not len(rows):return
    return (int(cols.min()),int(rows.min()),int(cols.max())+1,int(rows.max())+1)

def accent(c,original,little):
    # Same basic line as a letter without accent. The FNT table fixes the
    # positions and keeps its original offset for I of variable width.
    base,diacritic=unicodedata.normalize("NFD",c)
    x0,y0,x1,y1=limites(original)
    h,w=original.shape
    scale=8
    pad=2.49 if little else 2.26
    cap=base.isupper()
    bodyheight=(40 if cap else 32) if little else (46 if cap else 37)
    below=diacritic=='\u0327'
    low=y0 if below else max(y1-bodyheight,0)
    high=min(y1,low+bodyheight)
    if not below:
        # Search for accent cut. Some U are a pixel plus
        # I. A point of the stem must not widen the sign.
        rows=(original>112).sum(axis=1)
        gaps=[i+1 for i in range(low-3,low+2) if 0<i+1<y1 and rows[i]==0 and rows[i+1]>0]
        if gaps:low=min(gaps,key=lambda n:abs(n-low))
    field=original[low:high].copy()
    top=high if below else y0
    bot=y1 if below else low
    if bot<=top or min(field.shape)<1:raise ValueError((c,top,bot))
    # The accented i hash does not take a second point.
    surface=np.zeros_like(original)
    surface[low:high]=drawglyph(('I' if base=='i' else base),field,little)
    if base in 'iI':
        covered=limites(field[2:])
        if not covered:raise ValueError(c)
        a,b,d,e=covered
        ctr=(a+d)*.5
        col=Image.new("L",(w*scale,h*scale))
        width=3.41 if little else 3.14
        stroke(col,[[(scale*ctr-.5,scale*v-.5) for v in (low+width,high-width)]],255,scale*width-.5)
        surface=np.asarray(col.resize((w,h),Image.Resampling.LANCZOS))
    part=limites(original[top:bot])
    if not part:raise ValueError((c,base))
    a,b,d,e=part
    if below:
        # The cedilla connects to the bottom of the C.
        x=.5*(x0+x1)
        a,d=x-5.3,x+5.9
        b=-3.27
    code={
      '\u0301':'M0 100 L100 0','\u0300':'M0 0 L100 100',
      '\u0302':'M0 100 L50 0 L100 100','\u0308':'M0 50 M100 50',
      '\u0303':'M0 75 C26 -152 70 234 100 19',
      '\u0327':'M48 0 L25 36 C91 36 137 82 48 94 Q21 97 0 90'}[diacritic]
    radius=min(pad,(bot-top-b)*.47)
    if diacritic=='\u0308':radius=min(2.84,radius*1.12)
    sy=max(0,e-b-2*radius)
    sx=max(d-a-2*radius,0)
    g=Image.new("L",(w*scale,h*scale))
    paths2=[[(scale*((a+d)/2+sx*(u/100-.5))-.5,scale*(top+(b+e)/2+sy*(v/100-.5))-.5) for u,v in line]for line in paths(code)]
    stroke(g,paths2,255,scale*radius-.5)
    return np.maximum(surface,np.asarray(g.resize((w,h),Image.Resampling.LANCZOS)))

def drawglyph(c,original,little):
    if c in ACCENTS:return accent(c,original,little)
    h,w=original.shape
    bounds=limites(original)
    if not bounds or c not in TRACES:return original
    x0,y0,x1,y1=bounds
    # Width is in HD texels, not a fraction of a glyph's advance.
    radius=3.30 if little else 2.92
    if c in 'MWwm':radius-=.17
    if c in "1ilI!,.:":radius+=.16
    if c in '()[]/':radius-=.24
    if c in 'ÆæŒœß£¢€¥$#\\@%_~→←↓↑°‘’‚“”„*²³':radius-=.38
    if c in '²³°_~*':radius-=.4
    if c in '°':radius-=.28
    if c in '‐–—―':radius=min(radius,.42*(y1-y0))
    if c=='"':radius=min(radius,(x1-x0)*.186)
    if c in '…':radius+=.14
    k=8
    out=Image.new("L",(w*k,h*k))
    sx=max(x1-x0-2*radius,0)
    sy=max(y1-y0-2*radius,0)
    left=.5*(x0+x1-sx)
    top=.5*(y0+y1-sy)
    parts=[[(k*(left+sx*x*.01)-.5,k*(top+sy*y*(.00935 if c=='Q' else .01))-.5) for x,y in path] for path in paths(TRACES[c])]
    stroke(out,parts,255,radius*k-.5)
    return np.asarray(out.resize((w,h),Image.Resampling.LANCZOS))

def render(old,name,proof=None):
    """Treat the R, G and B coverage sheets independently, never the alpha byte."""
    metrics,chars=tables('fnt/ft_'+name+'.xf')
    done=0
    used=np.zeros(old.shape[:2]+(3,),bool)
    fresh=old.copy()
    for code,details,u,v in struct.iter_unpack('<4H',chars):
        c=chr(code)
        if c not in TRACES:continue
        _,_,w,h=struct.unpack_from('<bbBB',metrics,(details&1023)*4)
        x,y=u>>4,v>>2
        if not w or not h:continue
        if (u&15)>2 or x+w>1024 or y+h>old.shape[0]//4 or v&3:raise ValueError((name,c))
        key=np.s_[y*4:(y+h)*4,x*4:(x+w)*4,u&15]
        if used[key].any():raise ValueError(('Superposition',name,c))
        src=old[key]
        img=drawglyph(c,src,name=='sml')
        if not np.any(img>160):raise ValueError((name,c))
        if proof is not None:
            a,b=src/255.,img/255.
            proof.append((c,round(float(b.sum()/a.sum()),3),round(float(np.minimum(a,b).sum()/np.maximum(a,b).sum()),3)))
        fresh[key]=img
        used[key]=True
        done+=1
    if done!=len(TRACES) or not np.array_equal(fresh[:,:,3],old[:,:,3]):raise ValueError((done,len(TRACES)))
    return fresh
