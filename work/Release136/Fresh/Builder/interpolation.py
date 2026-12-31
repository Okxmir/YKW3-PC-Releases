"""Interpolation ×4 of the small icons of the watch. The filter reads only the texels of the extracted cell. The direction of the local ridge adjusts the elliptical core of 5 × 5 samples. Transition weights remain limited by the levels of the neighbourhood. Transparency is treated in alpha premultiplyed. No font, pallet or auxiliary shape."""
from PIL import Image
import numpy as np

def grille(v,filtre):
    h,w,c=v.shape
    return np.stack([np.asarray(Image.fromarray(v[:,:,i]).resize((4*w,4*h),filtre)) for i in range(c)],axis=2)

def voisins(a):
    s=np.pad(a,((2,2),(2,2),(0,0)),mode='edge')
    return s[2:-2,:-4],s[2:-2,4:],s[:-4,2:-2],s[4:,2:-2]

def moyenne(a):
    l,r,t,b=voisins(a)
    return .28*a+.18*(l+r+t+b)

def axes(v):
    # The structure tensor is calculated in the four channels together.
    l,r,t,b=voisins(grille(v,Image.Resampling.BICUBIC))
    gx,gy=r-l,b-t
    def dot(u,v):return np.sum(u*v,axis=2)
    g=np.stack((dot(gx,gx),dot(gy,gy),dot(gx,gy)),axis=2)
    a,b,c=moyenne(moyenne(g)).transpose(2,0,1)
    theta=.5*np.arctan2(2*c,a-b)
    coherence=np.hypot(a-b,2*c)/(a+b+400.)
    # Isotrope at one angle or in flats. Longer tangent on curves.
    tangent=.425+.40*coherence
    normal=.425-.092*coherence
    return np.cos(theta),np.sin(theta),.5/(normal*normal),.5/(tangent*tangent)

def agrandir(im):
    if im.mode!='RGBA':raise ValueError(im.mode)
    v=np.asarray(im.convert('RGBa'),dtype='float32')
    h,w=v.shape[:2]
    co,si,sn,st=axes(v)
    y,x=(np.mgrid[:4*h,:4*w].astype('float32')+.5)*.25-.5
    i,j=x.round().astype('int32'),y.round().astype('int32')
    dx,dy=i.astype('float32')-x,j.astype('float32')-y
    couleurs=np.zeros((4*h,4*w,4),'float32')
    poids=np.zeros((4*h,4*w,1),'float32')
    for ligne in range(-2,3):
        for colonne in range(-2,3):
            u,vv=dx+colonne,dy+ligne
            d=(co*u+si*vv)**2*sn+(co*vv-si*u)**2*st
            p=np.exp(-d)[:,:,None]
            couleurs+=p*v[np.clip(j+ligne,0,h-1),np.clip(i+colonne,0,w-1)]
            poids+=p
    # Interpolate with a shorter transition between two distinct levels.
    # The extremes belong to neighbouring texels, never to a invented palette.
    surface=couleurs/poids
    fenetre=np.lib.stride_tricks.sliding_window_view(
        np.pad(v,((1,1),(1,1),(0,0)),mode='edge'),(3,3),axis=(0,1))
    bas=fenetre.min(axis=(3,4))
    variation=fenetre.max(axis=(3,4))-bas
    mini=grille(bas,Image.Resampling.BILINEAR)
    etendue=grille(variation,Image.Resampling.BILINEAR)
    t=np.clip((surface-mini)/np.maximum(etendue,1),0,1)
    r=.5+.5*np.tanh(3.55*(2*t-1))/np.tanh(np.float32(3.55))
    influence=.93*np.clip((etendue-12)/67,0,1)
    rgba=np.clip(surface+(r-t)*etendue*influence,0,255)
    rgba[:,:,:3]=np.minimum(rgba[:,:,:3],rgba[:,:,3:4])
    return Image.frombytes('RGBa',(4*w,4*h),np.rint(rgba).astype('uint8').tobytes()).convert('RGBA')
