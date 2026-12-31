"""Letters illustrated with buttons and mini-game. Contours closed in one hundredths, subtracted counterforms before the edge. The variable text of the game and scrolling numbers remain controlled by PICA."""
from functools import lru_cache
import math
import numpy as np
from PIL import Image,ImageDraw,ImageChops,ImageFilter
from drawing import Art,paths,grow,finish

# Each letter has an independent advance and a cap height. Rounded, slightly
# inclined terminals and a few raised baselines retain the original rhythm.
O="M51 0 C81 0 100 19 100 50 C100 81 79 100 49 100 C18 100 0 80 0 50 C0 20 21 0 51 0"
o="M51 26 C36 26 29 36 29 51 C29 65 36 74 50 74 C64 74 71 65 71 51 C71 36 64 26 51 26"
S="M88 3 L81 26 C67 22 46 22 44 31 C42 39 96 41 96 67 C96 93 66 103 8 98 L15 75 C34 80 55 79 56 70 C57 62 3 57 4 33 C5 10 39 -5 88 3"
s="M87 3 L78 27 C54 24 48 31 63 42 C80 54 93 60 93 71 C93 86 69 102 11 99 L15 77 C34 76 48 71 34 61 C11 45 4 40 4 30 C4 13 38 -3 87 3"
G={
'A':(.86,'M0 94 L31 3 L67 0 L100 94 L68 100 L63 84 L36 84 L31 100','M40 64 L60 64 L50 31'),
'B':(.77,'M3 3 C51 -4 88 0 88 25 Q88 38 73 46 C108 52 115 106 5 99','M34 22 C64 16 68 39 34 38 M35 59 C73 52 77 79 35 78'),
'C':(.8,'M95 8 L83 33 C65 20 36 25 36 50 C36 71 60 79 87 65 L100 88 C56 119 0 89 0 50 C0 13 55 -12 95 8'),
'D':(.85,'M2 3 C58 -5 100 2 100 46 C100 83 65 104 5 99','M35 25 C78 21 81 71 37 74'),
'E':(.67,'M5 3 L94 1 L95 22 L41 25 L41 39 L84 37 L85 59 L43 60 L42 77 L98 74 L96 98 L5 100'),
'F':(.7,'M4 3 L96 0 L97 22 L41 24 L42 44 L87 42 L87 64 L43 66 L43 98 L6 100'),
'G':(.86,'M94 9 L80 30 C48 15 28 33 33 56 Q37 75 60 75 L65 60 L50 60 L51 42 L100 41 L94 90 C44 116 0 90 0 49 C0 10 54 -12 94 9'),
'H':(.83,'M4 4 L36 2 L37 40 L61 39 L63 1 L96 0 L96 98 L62 100 L61 62 L37 64 L36 99 L3 100'),
'I':(.35,'M4 3 L95 0 L99 98 L5 100'),
'J':(.66,'M8 3 L93 0 L95 65 Q99 109 1 98 L2 74 Q55 81 54 64 L54 25 L10 26'),
'K':(.84,'M3 2 L33 1 L34 40 L69 0 L97 15 L60 54 L99 84 L73 100 L35 66 L36 98 L4 99'),
'L':(.67,'M4 2 L45 1 L44 76 L98 74 L96 98 L6 100'),
'M':(1.02,'M1 4 L27 0 L50 34 L73 1 L99 4 L98 99 L71 100 L70 43 L50 68 L29 45 L28 98 L3 99'),
'N':(.84,'M2 4 L32 1 L67 49 L66 2 L97 0 L98 96 L68 100 L36 51 L36 98 L5 100'),
'O':(.9,O,o),
'P':(.76,'M4 4 C60 -6 99 4 99 32 C99 59 75 70 40 70 L39 98 L5 100','M38 23 C76 18 76 49 39 48'),
'Q':(.93,O+' M50 70 L67 53 L101 85 L82 101',o),
'R':(.8,'M4 4 C66 -5 97 5 97 31 Q97 50 74 58 L100 90 L70 100 L44 65 L39 66 L38 99 L6 100','M38 23 C74 18 75 47 39 46'),
'S':(.63,'M77 1 L87 23 C61 22 49 31 67 43 C89 59 96 64 95 75 C93 89 50 101 5 100 L2 79 C31 75 52 73 31 57 C10 43 2 37 3 28 C6 9 40 0 77 1'),
'T':(.76,'M0 2 L98 0 L100 24 L68 25 L69 97 L33 100 L32 26 L1 27'),
'U':(.8,'M3 2 L37 0 L36 62 Q36 80 50 78 Q65 78 65 62 L65 2 L97 0 L97 68 C97 110 3 111 3 68'),
'V':(.82,'M0 6 L33 0 L51 59 L67 1 L100 6 L68 98 L35 100'),
'W':(1.12,'M1 6 L25 0 L35 53 L43 21 L61 20 L69 53 L77 0 L100 5 L82 98 L58 100 L51 69 L43 97 L19 99'),
'X':(.84,'M0 13 L25 0 L51 30 L76 0 L99 12 L69 48 L99 86 L74 100 L50 67 L26 99 L1 87 L31 49'),
'Y':(.86,'M0 12 L27 0 L51 34 L75 1 L100 13 L66 61 L65 98 L34 100 L35 61'),
'Z':(.77,'M7 1 L94 0 L96 23 L48 75 L96 73 L96 98 L3 100 L4 78 L53 24 L6 26'),
'a':(.7,'M67 5 L98 4 L99 97 L69 99 L68 90 C49 111 0 98 0 50 C0 10 40 -12 67 9','M67 37 C46 15 24 36 33 60 Q42 80 67 66'),
'b':(.68,'M3 3 L37 0 L36 32 C69 20 100 33 100 64 C100 92 69 105 3 98','M37 53 C72 42 79 81 38 78'),
'c':(.62,'M97 9 L79 35 C56 17 34 31 35 50 C37 73 61 79 84 61 L100 86 C60 119 0 93 0 50 C0 12 49 -14 97 9'),
'd':(.68,'M64 3 L96 0 L99 97 L69 99 L65 93 C39 110 0 91 0 65 C0 36 28 22 65 32','M65 53 C27 39 23 84 66 76'),
'e':(.66,'M65 95 C29 114 -1 88 0 49 C1 21 23 0 55 0 C90 0 110 33 93 57 Q79 77 50 58 L56 42 C78 49 74 25 54 25 C22 25 26 85 65 71'),
'f':(.48,'M93 2 L89 21 Q53 17 59 36 L96 35 L95 54 L63 55 L64 99 L19 100 L19 57 L2 57 L0 38 L18 37 Q10 -4 93 2'),
'g':(.69,'M65 3 L98 3 L98 63 C96 98 65 106 14 95 L18 76 Q64 87 65 62 C28 79 0 63 0 34 C0 6 35 -7 65 7','M63 22 C27 8 21 55 64 44'),
'h':(.66,'M3 3 L37 0 L36 32 C71 19 97 32 97 61 L99 97 L65 100 L62 62 Q60 45 37 53 L39 97 L5 100'),
'i':(.32,'M5 35 L90 34 L97 98 L13 100 M47 0 C110 0 111 28 50 28 C-8 28 -9 0 47 0'),
'j':(.38,'M31 28 L93 27 L98 76 Q97 100 4 99 L0 80 Q34 82 34 70 M60 0 C110 0 110 22 62 22 C12 22 12 0 60 0'),
'k':(.68,'M3 2 L36 0 L37 48 L69 28 L97 44 L63 63 L100 85 L75 100 L37 77 L38 97 L5 99'),
'l':(.31,'M5 2 L90 0 L97 99 L9 100'),
'm':(.96,'M3 6 L24 4 L26 12 Q43 -7 55 9 C79 -12 98 7 98 36 L99 97 L76 99 L74 39 Q71 21 61 36 L62 98 L40 99 L38 40 Q35 22 25 36 L26 97 L4 100'),
'n':(.67,'M2 6 L33 4 L35 12 C60 -13 96 -1 97 36 L100 97 L65 100 L62 44 Q59 19 35 37 L37 98 L4 100'),
'o':(.7,O,o),
'p':(.67,'M4 3 L35 2 L37 7 C63 -9 99 3 99 35 C99 64 70 79 37 69 L39 96 L6 100','M37 23 C71 9 77 60 38 49'),
'q':(.68,'M66 2 L98 1 L96 98 L63 100 L64 68 C28 79 1 64 1 35 C1 5 35 -9 66 8','M65 23 C28 12 23 58 64 49'),
'r':(.52,'M2 5 L44 2 L46 13 Q63 -3 99 1 L92 31 Q61 29 46 42 L48 97 L6 100'),
's':(.53,s),
't':(.53,'M16 4 L61 0 L63 23 L96 20 L97 42 L66 44 Q64 85 97 76 L93 98 Q16 106 18 47 L3 48 L0 27 L17 25'),
'u':(.69,'M2 4 L35 1 L37 58 Q38 83 65 66 L64 5 L97 2 L99 95 L68 98 L66 90 C43 111 4 98 4 68'),
'v':(.67,'M0 9 L32 0 L50 52 L67 1 L99 9 L65 98 L36 100'),
'w':(.94,'M0 8 L25 0 L34 50 L43 19 L59 18 L67 52 L76 0 L100 7 L82 97 L58 100 L50 70 L43 98 L19 100'),
'x':(.68,'M0 18 L26 0 L51 28 L75 0 L98 17 L71 50 L100 83 L77 100 L50 71 L25 99 L1 80 L30 50'),
'y':(.7,'M0 9 L32 0 L53 36 L68 1 L100 7 L48 100 L15 93 L36 62'),
'z':(.61,'M9 3 L94 0 L97 23 L51 69 L98 70 L96 96 L5 100 L4 77 L50 29 L9 31'),
'-':(.41,'M2 8 L97 0 L99 90 L4 100'),
'.':(.29,O),
"'":(.24,'M2 0 L98 3 L60 98 L18 100'),
'!':(.38,'M0 2 L98 0 L85 63 L18 64 M51 69 C112 69 109 99 52 100 C-4 101 -12 69 51 69'),
'?':(.57,'M4 10 C22 -3 87 -9 96 23 C106 46 66 45 68 64 L32 64 C27 36 66 35 58 26 Q52 19 13 30 M49 71 C77 70 80 99 50 100 C19 101 19 72 49 71'),
'×':(.85,'M1 14 L14 1 L50 36 L86 1 L99 14 L63 50 L99 86 L86 99 L50 64 L14 99 L1 86 L37 50'),
}

def mask(t,label,box,spacing=.082,skew=0,wave=1):
    """Fit the ink in its source box with its own advance and descenders."""
    x0,y0,w,h=box
    glyphs=[G[c] if c!=' ' else (.25,None) for c in label]
    A=sum(g[0] for g in glyphs)+spacing*(len(glyphs)-1)
    advance=w/A
    hv=h/(1.14 if any(c in 'gjpqy' for c in label) else 1.)
    result=t.mask()
    x=x0
    for i,(c,(a,ink,*holes)) in enumerate(zip(label,glyphs)):
        width=a*advance
        if ink:
            asc=1.0 if c.isupper() or c in 'bdfhijkl!?' or c.isdigit() else .762
            if c=='t':asc=.904
            if c in 'gjpqy':asc=.954 if c!='j' else 1.14
            if c in '-.':asc=.232
            if c in "'’":asc=.306
            if c in '×+¡¿ß':asc=1.
            if c in 'íì':asc=.82
            top=1.-asc+(.152 if c in 'gjpqy' else 0)
            if c=='-':top=.456
            if c in "'’":top=.02
            angle=wave*(-.033,.013,-.012,.025,.002,-.018,.012)[i%7]
            lift=wave*(0,-.013,.003,-.008,.013,.004,-.009)[i%7]
            draw=ImageDraw.Draw(result)
            for op,col in [(ink,255)]+[(s,0) for s in holes]:
                for contour in paths(op):
                    points=[]
                    for u,v in contour:
                        xp=x+u*.01*width+(angle+skew)*(.55-v*.01)*hv
                        yp=y0+(top+v*.01*asc+lift)*hv+angle*(u*.01-.5)*width
                        points.append((round(xp*t.k-.5),round(yp*t.k-.5)))
                    draw.polygon(points,fill=col)
        x+=(a+spacing)*advance
    return result

CHARBON=(37,27,34)
BLANC=(255,253,248)
ORANGE=(239,127,11)
def badge(t,lines,sel=False,rim=1.57):
    m=t.mask()
    for title,bounds in lines:m=ImageChops.lighter(m,mask(t,title,bounds))
    if sel:
        sable=grow(m,1.66*t.k)
        t.paint(grow(sable,1.92*t.k),ORANGE)
        t.paint(sable,(23,12,16))
        t.paint(m,BLANC)
    else:
        t.paint(grow(m,rim*t.k),BLANC)
        t.paint(m,CHARBON)
    return t

LIBELLES=(
 ('Inventory','Quests','Diary','Settings','Help','Critter/Collection','Yo-kai/Spots','Medals'),
 ('Medallium','Summon','','Trophies','Wanted/Yo-kai','Contacts','Battle','Medal/Swap'),
 ('Weather','Music','Movies','Yo-kai/Circles','KaiNet','','Build-a-Nyan','Treasure/Hunts'))
def application(title,sel):
    t=Art(64,32,12)
    lines=title.split('/')
    def box(i,word):
        two=len(lines)>1
        limit=(53 if sel else 50.2)
        h=(10.9 if sel else 10.1) if two else (13.48 if sel else 12.22)
        w=min(limit,h*(sum(G[c][0] if c!=' ' else .23 for c in word)+.092*(len(word)-1)))
        if len(word)>=5 and not two:w=min(w*1.08,limit)
        y=(4.12+i*12.69 if sel else 4.65+i*12.14) if two else (14.2 if sel else 13.95)
        return (31.46-w*.5,y,w,h)
    return badge(t,[(s,box(i,s)) for i,s in enumerate(lines)],sel)

# Numerals are split into individual sprites in all three counters.
G.update({
'0':(.8,O,'M50 21 C36 21 29 33 29 50 C29 67 36 79 50 79 C64 79 71 67 71 50 C71 33 64 21 50 21'),
'1':(.53,'M2 3 L86 0 L97 99 L37 100 L32 26 L6 28'),
'2':(.76,'M6 4 C82 -16 126 36 55 77 L97 75 L99 98 L3 99 L1 77 C69 48 59 19 12 27'),
'3':(.81,'M4 10 C52 -14 119 8 79 47 C117 73 83 112 6 96 L14 74 C56 85 76 57 29 59 L30 39 C72 41 59 12 16 31'),
'4':(.83,'M15 0 L43 4 L34 56 L56 57 L58 26 L83 28 L83 58 L99 61 L96 83 L80 82 L79 100 L50 99 L51 81 L1 76'),
'5':(.74,'M6 2 L95 0 L97 22 L41 24 L42 39 C112 34 125 104 8 99 L11 77 C64 81 77 51 9 60'),
'6':(.82,'M86 3 L78 24 Q44 18 36 44 C74 29 101 46 99 68 C95 110 0 116 0 60 C0 16 33 -5 86 3','M33 65 C56 49 81 61 66 74 C52 84 34 78 33 65'),
'7':(.82,'M2 0 L98 5 L98 25 L68 100 L36 96 L66 26 L33 24 L32 39 L1 38'),
'8':(.82,'M50 0 C87 0 114 23 84 48 C116 70 95 100 50 100 C5 100 -15 70 15 48 C-14 23 13 0 50 0',
   'M50 19 C74 19 75 40 50 40 C26 40 26 19 50 19 M50 59 C78 59 78 81 50 81 C21 81 21 59 50 59'),
'9':(.81,'M14 97 L22 76 Q56 82 64 56 C26 71 -1 54 1 32 C5 -10 100 -16 100 40 C100 84 67 105 14 97','M67 35 C44 51 19 39 34 26 C48 16 66 22 67 35'),
'/':(.56,'M79 0 L100 4 L22 100 L0 96')
})
