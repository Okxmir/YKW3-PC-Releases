"""Recomposes the lettering of small labels with the glyphs in the cartridge. The cells and the English text have been recorded on the boards mmname/en and mm_wmap. No entry of the script, text engine or ROM is changed."""
from pathlib import Path
import json,mmap,struct
import numpy as np
from PIL import Image,ImageChops,ImageDraw
from codec import EXTRACT,arc_index,expand
from inventory import xpck

FNT='fnt/ft_sml.xf'
NOMS=Path(__file__).parent/'scenarios/locations.json'

def tables(fnt=FNT):
    with (EXTRACT/'yw_a.fa').open('rb') as binary,mmap.mmap(binary.fileno(),0,access=mmap.ACCESS_COPY) as m:
        start,size=next((k,n) for name,k,n in arc_index(m) if name==fnt)
        k,n=next((k,n) for name,k,n in xpck(m,start,size) if name=='FNT.bin')
        data=m[k:k+n]
    if data[:6]!=b'FNTC01':raise ValueError('Different font')
    a,b,c,d,e=struct.unpack_from('<5H',data,28)
    metrics=expand(data[4*a:4*c])
    letters=expand(data[4*c:4*e])
    if len(metrics)!=b*4 or len(letters)!=d*8:raise ValueError('Tables de glyphes incorrectes')
    return metrics,letters

def catalogue():
    all_names={}
    for area,code,places,signs in json.loads(NOMS.read_text('utf8')):
        if code in all_names:raise ValueError(code)
        all_names[code]=(area,places,signs)
    if len(all_names)!=46 or [sum(len(x[i]) for x in all_names.values()) for i in [1,2]]!=[243,37]:
        raise ValueError('Incomplete site survey')
    return all_names

def font_image(net):
    from textures import candidates,open_image,RAW
    from fidelity import choix
    r=next(r for r in candidates().values() if r['name']==FNT+'/000.xi')
    with RAW.open('rb') as f:raw=open_image(f,r)
    protection=choix().get((r['gpu'],r['w'],r['h']),0)
    # Use the same independent channel reconstruction as the font pack.
    return Image.fromarray(net.textures([raw],4,0.,'polices',True,[protection])[0])

def direction(point,w=44):
    # The arrows touch the first or the last letter in some cells.
    # Mirror the outline around its axis, leaving a gap before the name.
    s=192
    mask=Image.new('L',(s,s))
    p=[(96,5),(173,84),(132,84),(132,187),(60,187),(60,84),(19,84)]
    ImageDraw.Draw(mask).polygon(p,fill=255)
    return mask.rotate({'^':0,'v':180,'<':90,'>':270}[point]).resize((w,w),Image.Resampling.LANCZOS)

class Lieux:
    def __init__(self,font):
        self.data=catalogue()
        self.glyphs={}
        self.lines={}
        metrics,letters=tables()
        bands=font.split()
        for code,data,u,v in struct.iter_unpack('<4H',letters):
            if not 32<=code<=255:continue
            # FNTC01 uses the low ten bits for a metrics record, then
            # the advance. The low nibble of U chooses an RGB channel.
            dx,dy,w,h=struct.unpack_from('<bbBB',metrics,(data&1023)*4)
            x,y=u>>4,v>>2
            if (u&15)>2 or x+w>1024 or y+h>144 or v&3:raise ValueError(code)
            mask=bands[u&15].crop((4*x,4*y,4*(x+w),4*(y+h)))
            self.glyphs[chr(code)]=(dx*4,dy*4,(data>>10)*4,mask)

    def word(self,text):
        known=self.lines.get(text)
        if known is not None:return known
        result=Image.new('L',(len(text)*80+40,85))
        pen=16
        for c in text:
            dx,dy,advance,glyph=self.glyphs[c]
            if c!=' ':
                dest=pen+dx,dy,pen+dx+glyph.width,dy+glyph.height
                if min(dest)<0 or not glyph.getbbox():raise ValueError((text,c))
                result.paste(ImageChops.lighter(result.crop(dest),glyph),dest)
            pen+=advance+1
        bounds=result.getbbox()
        if not bounds or bounds[2]>=result.width:raise ValueError(text)
        self.lines[text]=result.crop(bounds)
        return self.lines[text]

    def print_line(self,plane,text,x,y,w,h,sign=False,ratio=None):
        mask=self.word(text)
        k=min(.75 if not sign else .80,(h-7)/mask.height)
        if ratio is not None:k=min(k,ratio*1.35)
        desired=min(round(mask.width*min(k,ratio if ratio is not None else k)),w)
        k=min(k,max(.64,desired/mask.width*1.25))
        height=round(mask.height*k)
        if height<17 or desired<.35*mask.width:raise ValueError((text,mask.size,w,h))
        stamp=mask.resize((desired,height),Image.Resampling.LANCZOS)
        ink=np.asarray(stamp,dtype='float32')[:,:,None]/255
        ty=y+(h-height)//2
        tx=x+(w-desired)//2
        layer=plane[ty:ty+height,tx:tx+desired,:3]
        if np.min(plane[ty:ty+height,tx:tx+desired,3][ink[:,:,0]>.2])<220:
            raise ValueError('Lettre hors surface '+text)
        color=(253,254,255) if sign else (40,30,33)
        layer[:]=np.rint(layer*(1-ink)+ink*color)

    def plaque(self,cell,text):
        h,w=cell.shape[:2]
        yy,xx=np.mgrid[:h,:w].astype('float32')+.5
        R=h*.5
        edge=R-np.hypot(np.maximum(0,np.abs(xx-w/2)-(w/2-R)),yy-R)
        alpha=np.clip(edge-.4,0,1)[:,:,None]
        body=np.array([231,243,246],dtype='float32')
        sheen=np.clip((yy-4)/5,0,1)*np.clip((22-yy)/4,0,1)
        paper=body-sheen[:,:,None]*(12,12,12)
        cell[:,:,:3]=np.rint(cell[:,:,:3]*(1-alpha)+paper*alpha)
        self.print_line(cell,text,11,0,w-22,h)

    def sign(self,cell,text):
        h,w=cell.shape[:2]
        arrow=text[0]
        parts=text[1:].split('/')
        # Only the coloured interior is replaced. Keep the white border,
        # corner shadow, original direction and the line break of the sign.
        base=np.array([3,57,246],dtype='float32')
        cell[:,:,:3]=np.rint(base+np.linspace(5,-3,h)[:,None,None]).clip(0,255)
        icon=direction(arrow)
        x=w-52 if arrow=='>' else 8
        y=(h-icon.height)//2
        mask=np.asarray(icon,dtype='float32')[:,:,None]/255
        zone=cell[y:y+icon.height,x:x+icon.width,:3]
        zone[:]=np.rint(zone*(1-mask)+mask*255)
        off=8 if arrow=='>' else 58
        ratio=min(.80,(w-66)/max(self.word(line).width for line in parts))
        for k,line in enumerate(parts):
            self.print_line(cell,line,off,h*k//len(parts),w-66,h//len(parts),True,ratio)

    def apply(self,r,pixels):
        area,places,signs=self.data[r['gpu']]
        if r['name']!=area:raise ValueError(area)
        if pixels.shape!=(4*r['h'],4*r['w'],4):raise ValueError(area)
        occupied=np.zeros(pixels.shape[:2],dtype=bool)
        for group,op in [(places,self.plaque),(signs,self.sign)]:
            for text,x,y,w,h in group:
                region=np.s_[y*4:(y+h)*4,x*4:(x+w)*4]
                if occupied[region].any() or pixels[region].shape!=(h*4,w*4,4):
                    raise ValueError('Cellule de lieu '+text)
                occupied[region]=1
                op(pixels[region],text)
        return len(places),len(signs)
