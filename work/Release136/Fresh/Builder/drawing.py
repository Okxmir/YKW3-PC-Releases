"""Calibrated drawings in texels of 3DS boards, with local sampling."""
import math
from PIL import Image,ImageDraw,ImageFilter,ImageChops
import numpy as np
from letters import paths,stroke

CLEAR=(0,0,0,0)
def rgba(c):return (*c,255) if len(c)==3 else c

def grow(mask,r):
    r=int(round(r))
    if r<=0:return mask
    # Minkowski sum with a disc, no square corners or new dependency.
    res=mask
    def move(z,x,y):
        out=Image.new('L',z.size)
        out.paste(z,(x,y))
        return out
    for j in range(-r,r+1):
        m=round(math.sqrt(r*r-j*j))
        res=ImageChops.lighter(res,move(mask,-m,j))
        if m:res=ImageChops.lighter(res,move(mask,m,j))
    return res

def finish(image,w,h,bleed=2):
    # Pillow averages premultiplied colours. Extend colour under clear
    # samples only, leaving alpha untouched for GPU bilinear filtering.
    a=np.asarray(image.resize((w,h),Image.Resampling.LANCZOS)).copy()
    mask=a[:,:,3]>8
    for _ in range(bleed):
        s=np.pad(mask,1,mode='constant')
        pixels=np.pad(a[:,:,:3],((1,1),(1,1),(0,0)),mode='edge')
        tot=np.zeros((h,w,3),np.uint16)
        n=np.zeros((h,w),np.uint16)
        for i,j in [(0,1),(1,0),(2,1),(1,2)]:
            active=s[i:i+h,j:j+w]
            tot+=pixels[i:i+h,j:j+w]*active[:,:,None]
            n+=active
        fill=~mask&(n>0)
        if not fill.any():break
        a[fill,:3]=(tot[fill]+n[fill,None]//2)//n[fill,None]
        mask|=fill
    return a

class Art:
    """Coordinates correspond to the real unscaled PICA sprite."""
    def __init__(self,width,height,k=16):
        self.k=k
        self.w,self.h=width,height
        self.size=round(width*k),round(height*k)
        self.image=Image.new('RGBA',self.size)
    def rect(self,b):
        x,y,w,h=b
        return round(x*self.k),round(y*self.k),round((x+w)*self.k)-1,round((y+h)*self.k)-1
    def mask(self):return Image.new('L',self.size)
    def grad(self,colors,lo,hi):
        a,b=[np.array(rgba(q),dtype=np.float32)for q in colors]
        t=np.clip(((np.arange(self.size[1])+.5)/self.k-lo)/(hi-lo),0.,1.)[:,None]
        return Image.fromarray(np.rint(a*(1.-t)+b*t).astype('uint8')[:,None]).resize(self.size,Image.Resampling.NEAREST)
    def paint(self,mask,col,offset=(0,0)):
        if col is None:return
        if isinstance(col,Image.Image):layer=col.copy()
        else:layer=Image.new('RGBA',self.size,rgba(col))
        layer.putalpha(ImageChops.multiply(layer.getchannel('A'),mask))
        self.image.alpha_composite(layer,tuple(round(n*self.k) for n in offset))
    def path(self,cmd,col=None,edge=None,lw=.6,at=(0,0),scale=(1,1)):
        pts=[[(self.k*(at[0]+x*scale[0])-.5,self.k*(at[1]+y*scale[1])-.5) for x,y in p]for p in paths(cmd)]
        result=self.mask()
        draw=ImageDraw.Draw(result)
        if col is not None:
            for poly in pts:draw.polygon([(round(x),round(y)) for x,y in poly],fill=255)
            self.paint(result,col)
        if edge:
            line=self.mask()
            stroke(line,pts if col is None else [p+[p[0]] for p in pts],255,lw*self.k*.5-.5)
            self.paint(line,edge)
            result=ImageChops.lighter(result,line)
        return result
    def box(self,x,y,w,h,r,col,edge=None,lw=.55):
        mask=self.mask()
        bb=self.rect((x,y,w,h))
        ImageDraw.Draw(mask).rounded_rectangle(bb,r*self.k,fill=255)
        self.paint(mask,col)
        if edge:
            line=self.mask()
            ImageDraw.Draw(line).rounded_rectangle(bb,r*self.k,outline=255,width=round(self.k*lw))
            self.paint(line,edge)
        return mask
    def oval(self,x,y,w,h,col,edge=None,lw=.55):
        mask=self.mask()
        bb=self.rect((x,y,w,h))
        ImageDraw.Draw(mask).ellipse(bb,255)
        self.paint(mask,col)
        if edge:
            line=self.mask()
            ImageDraw.Draw(line).ellipse(bb,outline=255,width=round(self.k*lw))
            self.paint(line,edge)
        return mask
    def dot(self,x,y,r,col):
        return self.oval(x-r,y-r,2*r,2*r,col)
    def ink(self,cmd,col,w):
        return self.path(cmd,None,col,w)
    def glow(self,mask,col,blur,dx=0.,dy=0.):
        self.paint(mask.filter(ImageFilter.GaussianBlur(radius=blur*self.k)),col,(dx,dy))
    def result(self):
        return finish(self.image,round(self.w*4),round(self.h*4))

def patch(old,rect,img):
    x,y,w,h=[round(4*n)for n in rect]
    if isinstance(img,Art):img=img.result()
    if img.shape!=(h,w,4) or y<0 or x<0 or y+h>len(old) or x+w>old.shape[1]:raise ValueError((rect,img.shape,old.shape))
    old[y:y+h,x:x+w]=img

def avec_marge(drawing,gauche,haut,droite,bas):
    """Extends the retouch to transparent cell texels, keeping exactly the origin and extent sampled."""
    def build():
        source=drawing()
        t=Art(source.w+gauche+droite,source.h+haut+bas,source.k)
        t.image.alpha_composite(source.image,(gauche*t.k,haut*t.k))
        return t
    return build
