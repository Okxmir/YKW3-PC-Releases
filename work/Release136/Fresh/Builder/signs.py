"""Local lettering. The coordinates are specific to ALZP boards. The characters of the St. Peanutsburg ribbon follow the silhouette of the board. The other ribbons keep their own characters. No string is translated."""
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops

PEANUT='795a8b83bcb46129 5b88559640469b1a e89cc89910791213'

def pen(original,radius):
    h,w,_=original.shape
    k=5
    mask=Image.new('L',(k*w,k*h),0)
    edge=Image.new('L',mask.size,0)
    a=ImageDraw.Draw(mask)
    b=ImageDraw.Draw(edge)
    def draw(dx,dy,seq,cut=False):
        pts=[tuple(seq[:2])]
        i=2
        while i<len(seq):
            op=seq[i];i+=1
            if op=='L':
                pts.append(tuple(seq[i:i+2]));i+=2
            elif op=='C':
                x0,y0=pts[-1]
                x1,y1,x2,y2,x3,y3=seq[i:i+6];i+=6
                for n in range(1,21):
                    t=n/20;s=1-t
                    pts.append((s**3*x0+3*t*s*s*x1+3*t*t*s*x2+t**3*x3,
                                s**3*y0+3*t*s*s*y1+3*t*t*s*y2+t**3*y3))
            else:raise ValueError(op)
        points=[(round((x+dx)*k),round((y+dy)*k)) for x,y in pts]
        a.polygon(points,fill=0 if cut else 255)
        if cut:return
        b.polygon(points,fill=255)
        r=round(radius*k)
        b.line([*points,points[0]],width=2*r+1,fill=255,joint='curve')
        for x,y in points:b.ellipse((x-r,y-r,x+r,y+r),fill=255)
    def finish(dark,gold):
        aa=Image.Resampling.LANCZOS
        ink=np.asarray(mask.resize((w,h),aa),np.float32)[:,:,None]/255
        if radius==0:return np.rint(ink[:,:,0]*255).astype(np.uint8)
        alpha=np.asarray(edge.resize((w,h),aa))
        out=original.copy()
        out[:,:,:3]=np.rint((1-ink)*dark+ink*gold)
        out[:,:,3]=alpha
        # The outer border carries the outline colour under bilinear
        # filtering. Leave the other vacant texels of the sheet untouched.
        adjacent=np.asarray(Image.fromarray(alpha).filter(ImageFilter.MaxFilter(5)))>0
        vacant=(~adjacent)&(original[:,:,3]==0)
        out[vacant]=original[vacant]
        return out
    return draw,finish

def lettering_spb(original):
    """Traced from the yellow cartridge. Bezier curves, contours and crening in HD coordinates."""
    h,w,_=original.shape
    if (w,h)!=(576,96):raise ValueError((w,h))
    draw,finish=pen(original,6.7)
    C,L='C','L'
    # S, t and dot
    draw(21,24,[26,1,C,16,-2,1,3,1,13,C,0,20,10,26,10,30,C,10,33,6,33,1,33,L,0,42,C,12,46,26,42,26,31,
                C,26,23,17,18,17,14,C,17,11,22,10,26,11,L,26,1])
    for x in (52,342):
        draw(x,29,[5,1,L,19,1,L,19,8,L,24,8,L,24,18,L,19,18,L,20,25,C,20,27,22,28,24,28,
                   L,23,38,C,8,39,5,33,5,25,L,5,18,L,0,18,L,0,8,L,5,8,L,5,1])
    draw(84,54,[0,7,C,0,-2,14,-2,14,7,C,14,16,0,16,0,7])
    # P
    draw(128,22,[1,2,C,9,0,17,0,23,0,C,48,0,51,35,21,35,L,15,35,L,15,46,L,0,45,L,1,2])
    draw(128,22,[16,12,C,30,9,29,25,16,23,L,16,12],True)
    # e
    draw(172,36,[32,18,L,13,19,C,13,25,23,24,28,22,L,27,30,C,-8,42,-7,0,16,0,
                 C,30,0,37,8,32,18])
    draw(172,36,[13,13,C,14,6,23,6,23,12,L,13,13],True)
    # a
    draw(210,36,[38,1,L,39,31,L,27,31,L,26,29,C,13,37,0,29,1,16,C,1,6,11,-4,26,2,L,26,0,L,38,1])
    draw(210,36,[14,16,C,14,8,25,8,25,16,C,25,24,14,24,14,16],True)
    # n, u
    draw(256,36,[1,1,L,14,0,L,14,3,C,27,-4,39,2,39,15,L,40,31,L,26,32,L,25,16,C,25,9,15,9,15,16,L,14,31,L,0,31,L,1,1])
    for x in (300,446):
        draw(x,36,[0,1,L,14,1,L,14,15,C,14,22,24,22,24,15,L,24,0,L,38,1,L,37,31,L,25,31,L,25,29,
                   C,16,34,0,32,0,18,L,0,1])
    # s
    draw(372,37,[23,1,C,14,-2,1,0,1,9,C,1,14,9,18,9,20,C,9,22,5,22,1,22,L,0,30,C,12,33,24,30,24,21,
                 C,24,16,16,12,16,10,C,16,8,19,8,23,9,L,23,1])
    # b
    draw(401,22,[0,1,L,14,0,L,15,15,C,49,6,51,46,21,46,L,1,45,L,0,1])
    draw(401,22,[15,25,C,31,20,30,39,15,35,L,15,25],True)
    # r
    draw(492,36,[0,1,L,12,1,L,12,4,C,15,1,20,0,24,0,L,23,12,C,17,12,14,14,14,19,L,14,31,L,0,31,L,0,1])
    # g
    draw(518,36,[38,1,L,37,28,C,37,43,23,49,4,43,L,6,34,C,17,37,23,35,24,30,C,-9,38,-8,-6,25,1,
                 L,25,0,L,38,1])
    draw(518,36,[14,16,C,14,8,25,8,25,16,L,25,21,C,20,23,14,21,14,16],True)
    return finish((20,15,15),(253,205,12))

# Rectangles of characters measured on the headings of the general plane after
# The last number per column is the right edge.
# The layout retains the ribbon-specific angles, heights and wheelbases.
TITLES=[
 ('Springdale','1aeb38a6eac76751',
  [6,34,45,85,96,120,128,146,159,198,208,246,254,296,304,342,355,370,381,416]),
 ('Harrisville','3b3d4a53a20ab84d dfffe158dcaa02c7',
  [9,61,67,111,116,142,148,174,179,197,204,230,233,274,280,299,306,323,332,348,354,392]),
 ('San Fantastico','75b3aaeadd87da16 f69ea3c668ad3529',
  [5,34,37,76,82,122,149,181,185,224,230,270,273,296,300,340,344,368,372,396,400,418,423,457,459,498]),
 ('Old Springdale','693fcef4a0fea45d',
  [6,56,60,76,80,119,143,168,172,210,216,240,241,259,264,303,304,340,345,382,385,422,428,441,447,480]),
 ('Harrisville','57997f1112a43e44 774d73c8c4db8071',
  [9,61,67,111,116,142,148,174,179,197,204,230,233,274,280,299,306,323,332,348,354,392]),
 ('Sparkopolis','ec601cc8ea275c38 dcc0c37fc9828397',
  [6,34,40,80,83,122,128,152,156,194,197,235,240,280,283,321,326,341,347,364,370,394]),
 ("Hopper's Gorge",'de0c82dac0b39a67 4773b8e9051e3cfb',
  [8,51,54,88,90,127,131,166,172,203,207,228,231,240,245,268,291,336,338,371,376,396,399,432,436,467]),
 ('New Yo-Kai City','7e0113f82343ef02 b9165cbc072bb352 5d3c96c0e9d0451d',
  [8,50,54,84,87,128,150,190,190,223,226,247,250,288,292,326,329,345,369,411,413,430,432,454,456,496]),
]

def draw_letter(ch,kern,raw):
    """Local tracks reported to hunting and height of each sign."""
    x0,y0,x1,y1=kern
    C,L='C','L'
    def p(path,hole=False):
        pts=[];axis=0
        for v in path:
            if isinstance(v,str):pts.append(v)
            else:
                pts.append((y1-y0 if axis else x1-x0)*v/100)
                axis=1-axis
        raw(x0,y0,pts,hole)
    if ch in 'Oo':
        p([1,50,C,1,18,23,1,50,1,C,81,1,99,19,99,50,C,99,78,79,99,50,99,C,24,99,1,81,1,50])
        p([33,51,C,33,23,68,22,68,50,C,68,77,33,79,33,51],True)
    elif ch in 'Ss':
        p([94,3,C,53,-5,2,7,3,33,C,4,50,38,61,36,70,C,35,76,15,77,0,76,L,7,97,
           C,58,105,98,92,98,70,C,98,52,61,42,61,34,C,61,26,78,25,100,26,L,94,3])
    elif ch=='a':
        p([94,3,L,95,71,L,100,95,C,91,100,74,100,64,92,C,25,113,0,87,0,52,
           C,0,20,24,-6,63,4,L,94,3])
        p([35,51,C,35,27,64,22,64,48,L,64,63,C,51,75,35,70,35,51],True)
    elif ch=='p':
        p([1,1,L,32,1,L,33,4,C,70,-7,100,9,99,36,C,98,61,75,78,38,71,L,37,100,L,0,97,L,1,1])
        p([38,24,C,72,16,75,51,37,49,L,38,24],True)
    elif ch=='e':
        p([95,58,L,40,59,C,42,73,71,75,83,71,L,76,95,C,39,109,0,91,1,47,
           C,2,18,24,1,51,1,C,83,1,106,22,95,58])
        p([39,42,C,39,24,65,21,66,39,L,39,42],True)
    elif ch=='n':
        p([3,3,L,35,0,L,36,7,C,68,-9,93,4,95,43,L,100,93,C,91,100,71,102,64,95,
           L,60,51,C,59,32,38,34,38,52,L,37,99,L,0,97,L,3,3])
    elif ch=='d':
        p([61,0,L,99,1,L,94,74,L,100,96,L,67,99,L,63,94,C,34,105,0,91,1,65,
           C,1,40,26,23,60,31,L,61,0])
        p([35,65,C,35,47,62,47,62,62,C,62,81,35,81,35,65],True)
    elif ch=='g':
        p([99,4,L,96,60,C,94,92,61,107,9,94,L,15,74,C,44,80,61,78,63,65,
           C,30,76,0,61,0,35,C,0,13,22,-4,64,3,L,65,0,L,99,4])
        p([35,34,C,35,18,64,18,64,34,L,64,46,C,50,50,35,48,35,34],True)
    elif ch=='r':
        p([1,4,L,49,1,L,51,11,C,65,5,80,0,100,0,L,96,37,C,64,39,61,45,62,60,L,64,98,L,4,100,L,1,4])
    elif ch=='t':
        p([21,3,L,78,0,L,78,21,L,98,21,L,100,49,L,80,49,L,83,68,C,84,74,92,75,99,75,
           L,91,100,C,41,97,21,87,21,62,L,20,49,L,0,49,L,2,22,L,21,22,L,21,3])
    elif ch=='i':
        p([0,17,C,0,-6,98,-6,99,16,C,99,38,1,38,0,17])
        p([8,36,L,89,34,L,96,98,L,13,100,L,8,36])
    elif ch=='l':
        p([0,1,L,99,0,L,96,98,L,3,100,L,0,1])
    elif ch=='k':
        p([0,2,L,38,0,L,39,48,L,77,29,L,95,49,L,74,61,C,76,68,91,73,100,75,L,93,98,
           C,70,100,51,85,40,75,L,41,97,L,3,100,L,0,2])
    elif ch=='c':
        p([94,9,L,86,38,C,68,27,42,29,42,51,C,42,72,66,73,90,58,L,100,84,
           C,61,115,2,99,0,51,C,0,7,51,-11,94,9])
    elif ch=='v':
        p([0,19,L,32,1,L,51,46,L,70,0,L,100,15,L,66,97,L,33,100,L,0,19])
    elif ch=='w':
        p([0,9,L,25,1,L,34,35,L,39,7,L,60,6,L,68,36,L,76,0,L,100,7,L,84,98,
           L,58,100,L,49,72,L,42,98,L,16,100,L,0,9])
    elif ch=='y':
        p([0,10,L,32,0,L,51,29,L,69,2,L,100,14,L,40,100,L,10,89,L,33,57,L,0,10])
    elif ch=='G':
        p([88,6,L,80,31,C,48,20,33,34,35,54,C,36,72,50,78,67,71,L,68,60,
           L,55,59,L,56,40,L,99,41,C,104,86,80,99,49,99,C,15,99,0,81,1,49,C,1,11,43,-7,88,6])
    elif ch=='H':
        p([1,0,L,31,2,L,32,36,L,66,37,L,68,1,L,100,3,L,96,98,L,64,100,L,65,66,
           L,32,64,L,31,99,L,1,100,L,1,0])
    elif ch=='F':
        p([4,0,L,100,3,L,97,30,L,51,29,L,51,41,L,87,42,L,84,66,L,50,64,L,48,100,L,0,98,L,4,0])
    elif ch=='C':
        p([87,6,L,79,33,C,55,23,37,34,37,50,C,37,66,61,80,86,62,L,100,85,
           C,58,118,-1,96,1,50,C,4,12,43,-9,87,6])
    elif ch=='K':
        p([0,2,L,33,1,L,34,33,L,72,0,L,95,21,L,62,43,L,100,87,L,69,100,L,34,57,
           L,33,97,L,2,100,L,0,2])
    elif ch=='Y':
        p([0,13,L,31,0,L,51,29,L,70,0,L,100,11,L,65,60,L,63,100,L,29,97,L,31,60,L,0,13])
    elif ch=='N':
        p([0,3,L,33,0,L,68,49,L,69,1,L,100,2,L,96,96,L,64,99,L,31,53,L,34,98,L,2,100,L,0,3])
    elif ch=="'":
        p([0,1,L,100,0,L,74,89,L,26,100,L,0,1])
    elif ch=='-':
        p([5,1,L,100,7,L,98,97,L,0,96,L,5,1])
    elif ch=='ferryM':
        p([0,2,L,23,2,L,52,75,L,79,2,L,100,2,L,100,6,L,92,8,
           L,92,92,L,100,94,L,100,98,L,69,98,L,69,94,L,80,92,L,80,17,
           L,50,91,L,47,91,L,16,16,L,16,92,L,29,94,L,29,98,L,0,98,L,0,94,
           L,10,92,L,10,8,L,0,6])
    elif ch=='ferryI':
        p([1,1,L,99,1,L,99,5,L,66,8,L,66,92,L,99,95,L,99,99,L,1,99,
           L,1,95,L,34,92,L,34,8,L,1,5])
    elif ch=='ferryS':
        p([90,3,L,95,3,L,95,32,L,87,32,C,84,21,75,8,52,8,
           C,16,8,9,33,50,42,C,87,50,100,57,100,72,C,100,94,67,103,34,98,
           C,25,97,18,93,13,91,L,7,98,L,2,98,L,2,65,L,9,65,
           C,15,84,30,92,54,92,C,89,92,96,66,58,58,
           C,19,49,6,43,6,26,C,6,5,45,-6,82,8,L,90,3])
    elif ch=='ferryP':
        p([1,2,L,54,2,C,85,2,100,14,100,31,C,100,50,81,62,54,62,
           L,36,62,L,36,92,L,55,95,L,55,99,L,1,99,L,1,95,L,18,92,L,18,9,L,1,6])
        p([36,9,L,53,9,C,74,9,82,18,82,31,C,82,47,72,55,53,55,L,36,55],True)
    elif ch=='ferryO':
        p([50,0,C,80,0,100,20,100,50,C,100,80,80,100,50,100,
           C,20,100,0,80,0,50,C,0,20,20,0,50,0])
        p([49,7,C,70,7,84,23,84,52,C,84,78,72,93,51,93,
           C,30,93,16,77,16,48,C,16,22,28,7,49,7],True)
    elif ch=='pizzaP':
        p([1,1,L,57,1,C,81,1,99,10,99,31,C,99,48,85,61,55,61,L,39,61,
           L,39,91,L,53,94,L,53,99,L,1,99,L,1,94,L,12,91,L,12,9,L,1,6])
        p([39,9,L,48,9,C,63,9,71,16,71,30,C,71,45,63,53,48,53,L,39,53],True)
    elif ch=='pizzaI':
        p([3,1,L,97,1,L,97,6,L,74,9,L,74,91,L,97,94,L,97,99,L,3,99,
           L,3,94,L,26,91,L,26,9,L,3,6])
    elif ch=='pizzaZ':
        p([13,1,L,100,1,L,100,5,L,39,91,L,62,91,C,77,91,85,85,93,69,
           L,100,69,L,93,99,L,0,99,L,0,94,L,61,9,L,42,9,
           C,28,9,21,15,12,29,L,6,29])
    elif ch=='pizzaA':
        p([44,0,L,52,0,L,93,91,L,100,94,L,100,99,L,52,99,L,52,94,L,62,91,
           L,54,71,L,24,71,L,17,90,L,29,94,L,29,99,L,0,99,L,0,94,L,7,90])
        p([39,32,L,51,63,L,27,63],True)
    elif ch=='ferryL':
        p([0,2,L,58,2,L,58,6,L,36,9,L,36,92,L,69,92,C,83,92,91,82,94,67,
           L,99,67,L,96,99,L,0,99,L,0,95,L,17,92,L,17,9,L,0,6])
    elif ch=='ferryB':
        p([0,2,L,52,2,C,77,2,91,11,91,27,C,91,39,82,44,68,48,
           C,88,51,99,58,99,73,C,99,88,84,99,52,99,L,0,99,L,0,95,L,15,92,L,15,9,L,0,6])
        p([32,9,L,49,9,C,64,9,74,14,74,27,C,74,39,64,45,49,45,L,32,45],True)
        p([32,52,L,50,52,C,69,52,81,58,81,72,C,81,85,69,92,50,92,L,32,92],True)
    elif ch=='ferryR':
        p([0,2,L,48,2,C,73,2,88,12,88,29,C,88,43,76,51,58,54,L,88,91,
           L,100,95,L,100,99,L,75,99,L,44,57,L,31,57,L,31,92,L,45,95,
           L,45,99,L,0,99,L,0,95,L,14,92,L,14,9,L,0,6])
        p([31,9,L,46,9,C,61,9,71,16,71,29,C,71,42,61,50,46,50,L,31,50],True)
    elif ch=='ferryA':
        p([48,0,L,54,0,L,91,92,L,100,95,L,100,99,L,57,99,L,57,95,L,72,92,
           L,62,68,L,27,68,L,17,92,L,32,95,L,32,99,L,0,99,L,0,95,L,8,92])
        p([44,23,L,59,61,L,29,61],True)
    elif ch in ('ferryF','ferryE'):
        base=[0,2,L,94,2,L,98,28,L,91,28,C,85,11,82,9,65,9,
              L,32,9,L,32,44,L,63,44,L,68,31,L,75,31,L,75,65,L,68,65,
              L,63,52,L,32,52,L,32,92]
        if ch=='ferryE':
            base.extend([L,67,92,L,80,89,L,94,70,L,100,70,L,94,99])
        else:base.extend([L,53,95,L,53,99])
        base.extend([L,0,99,L,0,95,L,14,92,L,14,9,L,0,6])
        p(base)
    elif ch=='ferryY':
        p([0,2,L,42,2,L,42,6,L,30,9,L,54,49,L,77,9,L,65,6,L,65,2,L,100,2,
           L,100,6,L,89,9,L,58,56,L,58,92,L,72,95,L,72,99,L,29,99,L,29,95,
           L,42,92,L,42,57,L,11,9,L,0,6])
    elif ch=='ferryN':
        p([0,2,L,26,2,L,81,73,L,81,9,L,68,6,L,68,2,L,100,2,L,100,6,L,90,9,
           L,90,99,L,82,99,L,19,19,L,19,92,L,31,95,L,31,99,L,0,99,L,0,95,
           L,10,92,L,10,9,L,0,6])
    elif ch=='ferryD':
        p([0,2,L,49,2,C,77,2,100,21,100,49,C,100,77,81,99,48,99,
           L,0,99,L,0,95,L,13,92,L,13,9,L,0,6])
        p([30,9,L,45,9,C,71,9,83,27,83,50,C,83,74,70,92,46,92,L,30,92],True)
    elif ch=='ferryG':
        p([85,2,L,89,2,L,92,34,L,85,34,C,78,15,68,8,52,8,
           C,28,8,18,29,18,52,C,18,78,31,93,53,93,C,64,93,73,91,78,86,
           L,78,62,L,61,58,L,61,54,L,100,54,L,100,58,L,93,62,L,93,88,
           C,82,96,66,100,52,100,C,21,100,1,80,1,51,C,1,19,23,0,53,0,
           C,67,0,74,3,81,7])
    else:raise ValueError(ch)

def city_title(original,index):
    label,_,columns=TITLES[index]
    letters=label.replace(' ','')
    if len(letters)*2!=len(columns) or original.shape!=(76,512,4):
        raise ValueError((label,letters,columns,original.shape))
    w,h=512,76
    tall=index in (1,2,4)
    past=index in (3,4)
    raw,finish=pen(original,6.1 if index!=7 else 5.85)
    for ch,x0,x1 in zip(letters,columns[::2],columns[1::2]):
        top=32 if ch.isupper() or ch in "dlki'" else 39 if ch=='t' else 57 if ch=='-' else 45
        base=48 if ch=="'" else 64 if ch=='-' else 87 if ch in 'pgy' else 75
        if tall:
            top=32+(top-32)*1.25
            base=32+(base-32)*1.25
        # The source runs almost flush with the borders. Keep at least
        # 2 HD pixels of transparent gutter around the outer stroke.
        left=10+(x0-6)*.983
        right=10+(x1-6)*.983
        draw_letter(ch,(left,top-20,right,base-20),raw)
    return finish((66,21,18),(241,219,185)) if past else finish((20,15,15),(253,205,12))

FERRY='1e785e86e4bad934 b9ee4b0aa2036425'
HULL='7b14c90f04df144f'

def mimisippo(original,small):
    """The two real cartridges of the ship. The leggings follow the path of the hull."""
    raw,finish=pen(original,0)
    if small:
        x0,y0,top,base=616,8,15,52
        columns=[619,660,673,686,699,740,752,764,777,802,812,825,839,865,876,901,911,947]
        ink=(56,56,88)
    else:
        x0,y0,top,base=8,4,11,73
        columns=[15,92,111,137,156,232,249,276,296,339,356,382,402,449,467,514,531,593]
        ink=(131,22,22)
    for ch,left,right in zip('MIMISIPPO',columns[::2],columns[1::2]):
        draw_letter('ferry'+ch,(left-x0,top-y0,right-x0,base-y0),raw)
    # The plate colour is supplied by the mesh. Keep its silhouette out
    # of this transparent ink layer, including the holes inside P and O.
    alpha=finish(None,None)
    out=original.copy()
    out[np.asarray(Image.fromarray(alpha).filter(ImageFilter.MaxFilter(5)))>0,:3]=ink
    out[:,:,3]=alpha
    return out

def transfer(base,mask,colour):
    ink=np.asarray(mask,np.float32)[:,:,None]/255.
    base[:,:,:3]=np.rint((1-ink)*base[:,:,:3]+ink*colour)

def ferry_print(original,font):
    """Two tones of enamel on the curved edge of the bridge."""
    if original.shape!=(46,262,4):raise ValueError(original.shape)
    out=original.copy()
    # Preserve the three bands, their highlights and the sill. Rebuild
    # only rows occupied by type, from neighbouring unprinted enamel.
    for y0,y1 in [(6,20),(21,39)]:
        for i in range(y0,y1):
            t=(i-y0+1)/(y1-y0+1)
            if y0==6:l,r=57,198
            else:l,r=12,257
            out[i,l:r,:3]=np.rint((1-t)*original[y0-1,l:r,:3]+t*original[y1,l:r,:3])
    for text,box in [('THANK YOU FOR USING',(62,8,194,19)),
                     ('WATER FRONT FERRY LANDING',(14,23,250,37))]:
        l,t,r,b=box
        letters=font.word(text).resize((r-l,b-t),Image.Resampling.LANCZOS)
        mask=Image.new('L',(262,46))
        mask.paste(letters,(l,t))
        shadow=Image.new('L',mask.size)
        shadow.paste(mask,(0,1))
        transfer(out,shadow.point(lambda u:u*.72),(91,23,39))
        transfer(out,mask.filter(ImageFilter.MaxFilter(3)).point(lambda u:u*.38),(255,248,224))
        transfer(out,mask,(210,47,45))
    return out

PIZZA='f4f94b6e90bc95e9 97b34cfdea96915f'
QUAY=FERRY.split()[0]

def transparent_type(old,mask,ink,shade=None,offset=(0,1)):
    """Letter cut, without painting an opaque background on the model."""
    colour=np.empty_like(old)
    colour[:,:,:3]=ink
    colour[:,:,3]=0
    if shade:
        shadow=Image.new('L',mask.size)
        shadow.paste(mask,offset)
        colour[:,:,:3]=shade[:3]
        colour[:,:,3]=np.asarray(shadow.point(lambda p:p*shade[3]/255))
    fg=Image.new('RGBA',mask.size,(*ink,255))
    fg.putalpha(mask)
    pic=np.array(Image.alpha_composite(Image.fromarray(colour),fg))
    pic[pic[:,:,3]==0,:3]=ink
    return pic

def pizza_print(old):
    raw,finish=pen(old,0)
    for ch,x0,x1 in zip('PIZZA',(6,36,55,86,115),(31,51,83,114,146)):
        draw_letter('pizza'+ch,(x0,4,x1,36),raw)
    return transparent_type(old,Image.fromarray(finish(None,None)),(255,244,206),(18,43,33,216),(1,2))

def spaced(font,word,spacing=4,weight=0):
    characters=[]
    for c in word:
        if c==' ':glyph=Image.new('L',(16,1))
        else:
            glyph=font.word(c)
            if weight:
                f=ImageFilter.MaxFilter if weight>0 else ImageFilter.MinFilter
                glyph=glyph.filter(f(1+2*abs(weight)))
        characters.append(glyph)
    h=max(c.height for c in characters)
    w=sum(c.width for c in characters)+spacing*(len(characters)-1)
    line=Image.new('L',(w,h))
    x=0
    for glyph in characters:
        line.paste(glyph,(x,(h-glyph.height)//2))
        x+=glyph.width+spacing
    return line

def stencil(old,font,word,frame,spacing=4,weight=0):
    l,t,w,h=frame
    base=Image.new('L',(old.shape[1],old.shape[0]))
    glyphs=spaced(font,word,spacing,weight)
    base.paste(glyphs.resize((w,h),Image.Resampling.LANCZOS),(l,t))
    return base

def trading(old,font):
    a=stencil(old,font,'SPRINGDALE',(5,4,152,17),4,-1)
    b=stencil(old,font,'TRADING',(5,28,106,17),4,-1)
    return transparent_type(old,ImageChops.lighter(a,b),(254,251,249),(52,38,54,170),(1,1))

def cafe(old,font):
    h,w,_=old.shape
    signal=Image.new('L',(w*5,h*5))
    ImageDraw.Draw(signal).rounded_rectangle((7,13,455,84),radius=34,fill=255)
    ink=stencil(old,font,'CAFETERIA',(7,5,78,10),7)
    out=transparent_type(old,signal.resize((w,h),Image.Resampling.LANCZOS),(10,117,91))
    transfer(out,ink,(223,250,195))
    return out

def neon(old,font,exterior):
    h,w,_=old.shape
    out=old.copy()
    if exterior:
        # Keep the orange wall, including the blue fringe of light.
        out[6:28,5:55,:3]=(93,72,93)
    else:
        out[:]=0
    light=Image.new('L',(w*5,h*5))
    ImageDraw.Draw(light).rounded_rectangle((7,9,(w-2)*5,(h-2)*5),radius=23,outline=255,width=14)
    lamp=light.resize((w,h),Image.Resampling.LANCZOS)
    sign=stencil(old,font,'OPEN',(8,(h-15)//2,w-16,15),3,-1)
    back=Image.fromarray(out)
    for mask,col in ((lamp,(30,135,255)),(sign,(255,57,102))):
        for glow,density in ((2,185),(0,255)):
            layer=Image.new('RGBA',mask.size,(*col,255))
            layer.putalpha(mask.filter(ImageFilter.GaussianBlur(glow)).point(lambda p:p*density/255))
            back=Image.alpha_composite(back,layer)
    return np.array(back)

def fill_rows(old,frame):
    """Reconnect the paint above and below a line while retaining the side trim."""
    l,t,w,h=frame
    y=np.linspace(0,1,h+2)[1:-1,None,None]
    old[t:t+h,l:l+w,:3]=np.rint((1-y)*old[t-1,l:l+w,:3]+y*old[t+h,l:l+w,:3])

def fill_columns(old,frame):
    l,t,w,h=frame
    x=np.linspace(0,1,w+2)[None,1:-1,None]
    old[t:t+h,l:l+w,:3]=np.rint((1-x)*old[t:t+h,l-1:l,:3]+x*old[t:t+h,l+w:l+w+1,:3])

def rim(old,mask,tint,col,expand=3):
    transfer(old,mask.filter(ImageFilter.MaxFilter(expand)),tint)
    transfer(old,mask,col)

def pier(old,font,second=False):
    out=old.copy()
    if second:
        # Keep the gold frame and the two leaf-shaped ornaments.
        fill_columns(out,(39,12,190,24))
        a=stencil(out,font,'FERRY LANDING',(43,15,181,18),4,-1)
        rim(out,a,(53,39,14),(215,176,91))
    else:
        fill_rows(out,(10,9,225,31))
        raw,finish=pen(old,0)
        left=15
        for c,advance in zip('FERRY LANDING',(15,16,19,19,19,8,16,18,20,19,9,20,19)):
            if c!=' ':draw_letter('ferry'+c,(left,14,left+advance-1.6,35),raw)
            left+=advance
        a=Image.fromarray(finish(None,None))
        rim(out,a,(80,69,67),(245,242,224))
    return out

def bookshop(old,font):
    out=old.copy()
    fill_columns(out,(66,9,242,32))
    raw,finish=pen(old,0)
    for ch,x0,x1 in zip('LIBRA',(72,91,104,126,150),(90,102,124,150,173)):
        draw_letter('ferry'+ch,(x0,14,x1,35),raw)
    transfer(out,Image.fromarray(finish(None,None)),(225,183,91))
    for label,box in [('BOOK',(184,12,52,12)),('STATIONERY',(184,26,118,12))]:
        transfer(out,stencil(out,font,label,box,4,0),(235,197,107))
    return out

def counter(old,font):
    out=old.copy()
    # The orange hot spot from the lamps continues behind the hot-dog board.
    fill_rows(out,(3,11,194,47))
    for label,box in [('HOTDOG  PRETZEL',(6,14,187,16)),('ICE CREAM  JUICE',(6,38,172,16))]:
        a=stencil(out,font,label,box,3,1)
        shade=Image.new('L',a.size)
        shade.paste(a,(1,1))
        transfer(out,shade,(142,79,31))
        transfer(out,a,(255,239,146))
    return out

def barber(old,font):
    out=old.copy()
    for box,label,rect in [((39,17,101,17),'BARBER SHOP',(44,20,91,11)),
                         ((21,36,137,23),'HEADLIGHT',(25,39,127,16))]:
        fill_rows(out,box)
        a=stencil(out,font,label,rect,5,1)
        transfer(out,a,(239,247,254))
    return out

def recipes(font):
    work=[(PEANUT,(0,48,144,72),'St. Peanutsburg',lettering_spb)]
    for index,(title,hashes,_) in enumerate(TITLES):
        bottom=128 if index==0 else 64
        work.append((hashes,(0,bottom-19,128,bottom),title,lambda original,i=index:city_title(original,i)))
    work.extend([
        (HULL,(2,1,150,20),'MIMISIPPO',lambda a:mimisippo(a,False)),
        (HULL,(154,2,238,15),'MIMISIPPO',lambda a:mimisippo(a,True)),
        (FERRY,(893,90,1024,113),'THANK YOU FOR USING / WATER FRONT FERRY LANDING',lambda a:ferry_print(a,font))
    ])
    work.extend([
        (PIZZA,(436,128,512,149),'PIZZA',pizza_print),
        (PIZZA,(464,149,511,159),'CAFETERIA',lambda a:cafe(a,font)),
        (PIZZA,(424,401,506,426),'SPRINGDALE TRADING',lambda a:trading(a,font)),
        (PIZZA,(433,150,464,164),'OPEN',lambda a:neon(a,font,False)),
        (PIZZA,(332,145,362,162),'OPEN',lambda a:neon(a,font,True))
    ])
    work.extend([
        (FERRY,(772,78,892,103),'FERRY LANDING',lambda a:pier(a,font)),
        (FERRY,(893,66,1024,90),'FERRY LANDING',lambda a:pier(a,font,True)),
        (QUAY,(847.5,7,1022,32),'LIBRA / BOOK STATIONERY',lambda a:bookshop(a,font)),
        (QUAY,(915,121,1024,153),'HOTDOG PRETZEL / ICE CREAM JUICE',lambda a:counter(a,font)),
        (QUAY,(0,83,86,122),'BARBER SHOP / HEADLIGHT',lambda a:barber(a,font))
    ])
    return work
