"""Reconstruction by cover of the game masks. Without OCR or police substitution."""
import torch
import torch.nn.functional as F

@torch.inference_mode()
def contours(atlas, facteur, pas=6, contraste=.48, correction=.64):
    # Each RGB channel holds a different sheet of glyphs. All operations
    # are channel-independent, including local intensity bounds.
    x=atlas[:,:3].float().contiguous()
    def grow(a):
        return F.interpolate(a,scale_factor=facteur,mode='bicubic',align_corners=False)
    high=F.interpolate(F.max_pool2d(x,3,1,1),scale_factor=facteur,mode='nearest')
    low=-F.interpolate(F.max_pool2d(-x,3,1,1),scale_factor=facteur,mode='nearest')
    # Allow partial coverage to resolve at the tip of a stroke. Source
    # neighbourhoods that are fully blank or solid still stay so.
    high=(high+(high*(1-high))*.82).clamp_(0,1)
    low=(low-low*(1-low)*.82).clamp_(0,1)
    def limit(a):return torch.minimum(high,torch.maximum(low,a))
    y=limit(grow(x))
    for _ in range(pas):
        residual=x-F.avg_pool2d(y,facteur,facteur)
        # Back-project each stroke's area rather than allowing thin details
        # and accent marks to vanish below a hard threshold.
        z=(y+correction*grow(residual)).clamp_(0,1)
        # Subpixel curvature flow with soft contrast. Restrict its support to
        # actual neighbourhoods in this sheet, even across fully clear cells.
        blur=F.avg_pool2d(z,3,1,1,count_include_pad=False)
        z=z.lerp(blur,.46)
        y=limit(z+(z-.5)*z*(1-z)*(4*contraste))
    return y

def exemples():
    from textures import candidates,open_image,WORK,RAW
    from PIL import Image,ImageDraw
    from enhance import Anime
    import numpy as np
    modes=[(0,0.,0.),(6,.22,.85),(6,.31,.9),(7,.38,.97),(10,.43,1.)]
    out=WORK/'essais/typo2'
    out.mkdir(exist_ok=True,parents=True)
    net=Anime()
    for r in candidates().values():
        if r['cat']!='polices':continue
        with RAW.open('rb') as f:im=open_image(f,r)
        x=net.tensor([im])
        k=4
        arr=[]
        for i,(pas,amt,fidelity) in enumerate(modes):
            y=contours(x,k,pas,amt,fidelity)
            if i==0:y=((y-.5)*1.12+.5).clamp_(0,1)
            err=(F.avg_pool2d(y,k,k)-x[:,:3]).abs()
            print(r['gpu'],i,'couverture moyenne',round(float(err.mean())*255,2),'écart 99%',round(float(torch.quantile(err,.99))*255,2),flush=True)
            pic=net.pixels(y)[0]
            little=r['h']<160
            # Ranges correspond to actual rows of the two supplied atlases.
            regions=[(0,46,127,231,141),(0,107,153,297,168),(2,0,158,183,176)] if not little else [(0,0,116,191,131),(1,0,126,194,139),(2,481,115,673,130)]
            lines=[]
            for channel,x0,y0,x1,y1 in regions:
                a=pic[y0*k:y1*k,x0*k:x1*k,channel]
                lines.append(252-(a.astype(np.float32)*.87).round().astype('u1'))
            rect=Image.new('L',(810,sum(v.shape[0] for v in lines)+16),252)
            offset=1
            for v in lines:
                rect.paste(Image.fromarray(v),(38,offset));offset+=v.shape[0]+5
            draw=ImageDraw.Draw(rect);draw.text((8,8),str(i),fill=0)
            arr.append(rect)
        sheet=Image.new('L',(810,arr[0].height*len(arr)),225)
        for i,img in enumerate(arr):sheet.paste(img,(0,i*img.height))
        dest=out/(r['gpu']+'.png')
        if not dest.exists():sheet.save(dest)
if __name__=='__main__':exemples()
