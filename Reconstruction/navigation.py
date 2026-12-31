"""Small cells of both planes, race and mission ribbon. Each co-ordinate is that of reading the game on an original board. We work before rotation and in premultipled colors. The changes of lens and the different phases of the gauge remain controlled by the game."""
from functools import lru_cache
import numpy as np
from PIL import Image
from editions import onglet,carte,orienter
from extract import open_image
from resampling import agrandir
from instruments import RACCOURCIS,planches

BANDEAU='04c17a6efd110441'
REPERES='a73afb9e2c782c0d'
DESTINATION='5d55b5e5044734e3'
MOTS={'en':'Switch','fr':'Permuter','de':'Wechseln','it':'Cambia','es':'Cambiar'}
# Two bottoms and moving elements of the gauge. The game performs the
# turn around and decide the number of segments to show.
COURSE=((1,1,22,21),(25,1,22,21),
        (1,73,7,7),(9,73,6,7),(17,73,7,7),(25,73,6,7),
        (105,1,7,7),(113,1,6,7),(105,9,7,7),(113,9,6,7))
PLAN=(
    (0,0,30,22,'camera-gauche'),(32,0,30,22,'camera-droite'),
    (176,200,28,28,'objectif-histoire'),(204,200,28,28,'objectif-secondaire'),
    (176,228,28,28,'objectif-suivi'),
    (208,168,24,28,'bulle'),(232,168,24,28,'bulle-barree'),
    (232,196,24,28,'plan-actif'),(232,224,24,28,'plan-inactif'),
    (192,120,18,18,'zoom-bleu'),(210,120,18,18,'zoom-dore'),
    (228,120,8,26,'zoom-echelle'))
MISSION=((0,195,48,29,'mission-histoire'),(48,195,48,29,'mission-a-faire'),
         (96,195,48,29,'mission-bleue'),(144,195,48,29,'mission-orange'))
FLECHES=((0,1,8,16,'direction'),(10,0,18,18,'fanion-bleu'),(28,0,18,18,'fanion-orange'))
EPINGLES=((0,0,14,18,'epingle-1'),(14,0,14,18,'epingle-2'),(28,0,16,16,'epingle-3'))
TABLES={RACCOURCIS:PLAN,BANDEAU:MISSION,REPERES:FLECHES,DESTINATION:EPINGLES}
LANGUE={r[-1] for r in PLAN+MISSION if r[-1].startswith(('objectif-','plan-')) or r[-1]=='mission-a-faire'}

@lru_cache(maxsize=5)
def originaux(lg):
    fichiers={(f'yw_lg_{lg}.fa',f'data/menu/win_{lg}.xa/008.xi'):(BANDEAU,(256,256)),
              ('yw_a.fa','data/menu/mm_icon.xa/001.xi'):(REPERES,(256,128)),
              ('yw_a.fa','data/menu/mm_icon.xa/003.xi'):(DESTINATION,(128,64))}
    src={RACCOURCIS:planches(lg)[RACCOURCIS]}
    with (carte(lg)/'tuiles.bin').open('rb') as f:
        for r in onglet(lg):
            k=r['archive'],r['name']
            if r['level']!=0 or k not in fichiers:continue
            ref,taille=fichiers[k]
            code=orienter(f,r)
            img=open_image(f,r)
            if ref in src or img.mode!='RGBA' or img.size!=taille:raise ValueError((lg,k))
            if ref in (REPERES,DESTINATION) and code!=ref:raise ValueError((lg,k,code))
            src[ref]=(code,img)
    if src.keys()!=TABLES.keys():raise ValueError((lg,src.keys()))
    return src

def lisser(q,pas=5,act=1.0,gradient=35,renfort=.35):
    # Diffusion along the edges of the drawing to its target resolution.
    # The structure tensor is calculated in the four channels together.
    z=np.asarray(q.convert('RGBa'),dtype='float32')
    src=z.copy()
    for _ in range(pas):
        a=np.pad(z,((1,1),(1,1),(0,0)),mode='edge')
        l,r,t,b=a[1:-1,:-2],a[1:-1,2:],a[:-2,1:-1],a[2:,1:-1]
        gx=(r-l)*.5
        gy=(b-t)*.5
        def dot(u,v):return np.sum(u*v,axis=2,keepdims=True)
        def moyenne(v):
            m=np.pad(v,((1,1),(1,1),(0,0)),mode='edge')
            return .2*(v+m[1:-1,:-2]+m[1:-1,2:]+m[:-2,1:-1]+m[2:,1:-1])
        xx,yy,xy=[moyenne(v) for v in (dot(gx,gx),dot(gy,gy),dot(gx,gy))]
        grad=xx+yy
        d=np.maximum(grad,5)
        dxx=l+r-2*z
        dyy=t+b-2*z
        dxy=(a[:-2,:-2]+a[2:,2:]-a[2:,:-2]-a[:-2,2:])*.25
        along=(yy*dxx+xx*dyy-2*xy*dxy)/d
        across=dxx+dyy-along
        u=grad/(grad+gradient**2)
        step=along+(1-u)*across*.56
        z+=act*(step*.215-(z-src)*.067)
    w=z.copy()
    for _ in range(3):
        m=np.pad(w,((1,1),(1,1),(0,0)),mode='edge')
        w=.2*(w+m[1:-1,:-2]+m[1:-1,2:]+m[:-2,1:-1]+m[2:,1:-1])
    z=np.clip(z+renfort*(z-w),0,255)
    z[:,:,:3]=np.minimum(z[:,:,:3],z[:,:,3:4])
    return Image.frombytes('RGBa',q.size,z.round().astype('uint8').tobytes()).convert('RGBA')

def profil(src):
    # Radial noise of the ring by sampling pixels of the same
    # radius. Calculation on the physical cell, without other pieces of the
    # The tip of the bubble is kept apart.
    w,h=src.size
    def rayons(k):
        y,x=(np.mgrid[0:k*h,0:k*w].astype('float32')+.5)/k
        return np.hypot(x-11.5,y-10.5),((y>15.5)&(x<6.5))
    coord,excl=rayons(1)
    orig=np.asarray(src.convert('RGBa'),dtype='float32')
    r=coord[~excl]
    valeurs=orig[~excl]
    sample=np.arange(0,17,.025,dtype='float32')
    weights=np.exp(-.5*((sample[:,None]-r[None,:])/.305)**2)
    bands=(weights@valeurs)/np.maximum(weights.sum(axis=1,keepdims=True),.00001)
    rayon,coin=rayons(4)
    q=bands[np.minimum((rayon/.025).round().astype(int),len(sample)-1)]
    a=q[:,:,3:]
    alpha=np.clip((a-128)*2.1+128,0,255)
    q=q*(alpha/np.maximum(a,1))
    classique=np.array(agrandir(src).convert('RGBa'),dtype='float32')
    # The pixels near the arrow are the only ones to break the symmetry.
    extra=np.clip((classique[:,:,3:]-alpha)/30,0,1)*coin[:,:,None]
    q+=extra*(classique-q)
    q[:,:,:3]=np.minimum(q[:,:,:3],q[:,:,3:])
    fond=Image.frombytes('RGBa',(4*w,4*h),np.clip(q,0,255).round().astype('uint8').tobytes()).convert('RGBA')
    return lisser(fond,1,1,24,.76)

TITRE_PLAN={'en':'Map','fr':'Carte','de':'Karte','it':'Mappa','es':'Mapa'}
@lru_cache(maxsize=5)
def caracteres(lg):
    import struct
    from locations import tables
    # Fat and approach come from the game. Expand the masks of the
    # Normal font of the cartridge, before you put them on the thumbnails.
    police='fnt/ft_nrm.xf'
    metrics,letters=tables(police)
    ref,=[r for r in onglet(lg) if r['level']==0 and r['name']==police+'/000.xi']
    with (carte(lg)/'tuiles.bin').open('rb') as f:
        band=open_image(f,ref).split()
    glyphes={}
    for code,details,u,v in struct.iter_unpack('<4H',letters):
        if not 32<=code<=255:continue
        dx,dy,w,h=struct.unpack_from('<bbBB',metrics,(details&1023)*4)
        x,y=u>>4,v>>2
        if (u&15)>2 or v&3:raise ValueError((lg,code))
        glyphes[chr(code)]=(dx,dy,details>>10,band[u&15].crop((x,y,x+w,y+h)))
    return glyphes

def relever(lg,texte,dimensions):
    table=caracteres(lg)
    bande=Image.new('L',(len(texte)*32,38))
    x=4
    for ch in texte:
        dx,dy,adv,g=table[ch]
        if not g.getbbox():raise ValueError((lg,ch))
        bande.paste(g,(x+dx,4+dy))
        x+=adv+1
    bande=bande.crop(bande.getbbox())
    w,h=dimensions
    wi=min(w,round(h*bande.width/bande.height))
    hi=min(h,round(1.36*wi*bande.height/bande.width))
    a=bande.resize((wi,hi),Image.Resampling.LANCZOS)
    r=np.asarray(a,dtype='float32')
    p=np.pad(r,1,mode='edge')
    bord=np.maximum.reduce((p[:-2,1:-1],p[2:,1:-1],p[1:-1,:-2],p[1:-1,2:]))
    r+=.18*(bord-r)
    return np.clip(.5+(r-94.)/121.,0,1)

def inscription(art,lg,nom):
    service=nom.startswith('plan-')
    text=(TITRE_PLAN if service else MOTS)[lg]
    ink=relever(lg,text,(73,24) if service else (98,25))
    im=np.array(art)
    h,w=ink.shape
    # Keep the transparency and colors of the cell itself.
    # The letters on the small cartridge are only 4 to 7 pixels.
    # Take back the visible plain background just below each word.
    y0,x0=(64,2) if service else (69,0)
    fond=im[98:108,34:70,:3] if service else im[101:107,4:93,:3]
    couleur=np.median(fond,axis=(0,1))
    reg=im[y0:,x0:,:3]
    fade=np.clip((np.arange(len(reg))+1)/4,0,1)[:,None,None]
    reg[:]=np.round(fade*couleur+(1-fade)*reg)
    x,y=((56-w//2,82-h//2) if service else (54-w//2,86-h//2))
    arr=im[y:y+h,x:x+w,:3]
    arr[:]=np.round(arr+(255.-arr)*ink[:,:,None])
    return Image.fromarray(im)

def tuiles_plan(lg):
    src=originaux(lg)
    for code,rectangles in TABLES.items():
        for x,y,w,h,nom in rectangles:
            im=src[code][1].crop((x,y,x+w,y+h))
            art=lisser(agrandir(im),8,.96,31,.6)
            if code==BANDEAU and nom!='mission-a-faire':
                # La courbe rouge occupe toute la tuile. En resserrant
                # Only the straight breaks, the gradient remains continuous.
                art=lisser(Image.blend(art,im.resize((4*w,4*h),Image.Resampling.BICUBIC),.29),10,1,25,.79)
            if nom.startswith(('objectif-','plan-')):
                art=inscription(art,lg,nom)
            yield code,x,y,nom,np.array(art)

def jauge(im,x,y,w,h):
    src=im.crop((x,y,x+w,y+h))
    if w>=10:return profil(src)
    # Isolate each piece with a transparent edge so that interpolation
    # respect the partial coverage texels to the edge of the cell.
    t=Image.new('RGBA',(w+2,h+2))
    t.paste(src,(1,1))
    q=t.resize((4*(w+2),4*(h+2)),Image.Resampling.BICUBIC)
    masque=lisser(q,6,1,23,.68)
    z=np.array(masque)
    z[:,:,3]=np.clip(128+(z[:,:,3].astype('float32')-128)*1.8,0,255).round()
    return Image.fromarray(z).crop((4,4,4*(1+w),4*(1+h)))
