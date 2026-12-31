"""Preserves microdetails and coverage of sensitive textures. The identification is based on the measured deviations in the complete textures."""
from pathlib import Path
import collections,csv
ROOT=Path(__file__).resolve().parents[1]
LISTE=Path(__file__).with_name('fidelity.txt')

def profil(row):
    # Flags: 1 = coverage correction, 2 = shape detail, 4 = sparse bright pixels.
    # This never changes the source file, its aspect ratio or atlas coordinates.
    cat=row['categorie']
    if cat=='polices':return 0
    coeff=float(row['bords'] or 1)
    nb=int(row['nombre_bords'])
    surface=int(row['visible'])
    pix=int(row['w'])*int(row['h'])
    out=0
    if (float(row['alpha_mae'])>=3 or float(row['variation_couverture'])>=.015 or
            cat in ('interface','libelles') and float(row['alpha_mae'])>=1.8):
        out|=1
    if nb>=30 and coeff<.65 or nb>=100 and coeff<.72:
        out|=4
    elif (nb>=90 and coeff<.815 or float(row['rgb_mae'] or 0)>12.5) and cat!='effets':
        out|=2
    if surface<10 or pix<256:out&=1
    return out

def inventaire(tsv):
    from deliver import ecrire
    with tsv.open('r',encoding='utf8') as src:
        lignes=list(csv.DictReader(src,delimiter='\t'))
    par_cle={}
    for row in lignes:
        mask=profil(row)
        if mask:par_cle[(row['gpu'],row['w'],row['h'])]=mask
    ecrire(LISTE,''.join(' '.join(key)+' '+str(value)+'\n' for key,value in sorted(par_cle.items())))
    print('Retouches choisies',len(par_cle),collections.Counter(par_cle.values()))

def choix():
    if not LISTE.exists():return {}
    result={}
    for line in LISTE.read_text('ascii').splitlines():
        ident,w,h,mask=line.split()
        result[ident,int(w),int(h)]=int(mask)
    return result

def corriger(result,t,facteur,mask):
    import torch
    import torch.nn.functional as F
    def projeter(x,y,n,p,limite):
        # Back-project low-frequency colour error only into compatible source
        # neighbourhoods. Especially important for the points of a star field.
        def grand(s):return F.interpolate(s,scale_factor=facteur,mode='nearest')
        hi=grand(F.max_pool2d(x,3,1,1))
        lo=grand(-F.max_pool2d(-x,3,1,1))
        for _ in range(n):
            delta=x-F.avg_pool2d(y,facteur,facteur)
            ajuster=F.interpolate(delta,scale_factor=facteur,mode='bicubic',align_corners=False)
            y=(y+p*ajuster.clamp_(-limite,limite)).clamp_(0,1)
            y=y.maximum(lo).minimum(hi)
        return y
    if mask&1:
        result[:,3:4]=projeter(t[:,3:4].float(),result[:,3:4],2,.68,.26)
    if mask&6:
        ref=t[:,:3].float()
        y=result[:,:3]
        if mask&4:new=projeter(ref,y,3,.84,.83)
        else:new=projeter(ref,y,1,.43,.22)
        # Keep the original programme's bleed radii under transparent edges.
        premult=F.interpolate(t[:,3:4].float(),scale_factor=facteur,mode='bilinear',align_corners=False)
        mat=(premult*2-.5).clamp_(0,1)
        result[:,:3]=torch.lerp(y,new,mat)
    return result

def etude(codes):
    from textures import WORK,candidates,open_image,RAW,choose
    from PIL import Image
    from ai import Anime
    import torch
    import numpy as np
    net=Anime()
    with RAW.open('rb') as binary,torch.inference_mode():
        for r in candidates().values():
            if r['gpu'] not in codes:continue
            im=open_image(binary,r)
            f=choose(r)[0]
            base=Image.open(WORK/'essais'/('echelle-'+r['gpu']+'.png')).convert('RGBA')
            t=net.tensor([im])
            y=net.tensor([base]).float()
            src=np.asarray(im).astype(np.int16)
            for mask in (0,3,5):
                s=corriger(y.clone(),t,f,mask) if mask else y
                picture=Image.fromarray(net.pixels(s)[0])
                comp=np.asarray(picture.resize(im.size,Image.Resampling.BOX))
                diff=np.abs(comp-src)
                print(r['gpu'],mask,'écart sur aplats visibles / alpha',round(diff[src[:,:,3]>128,:3].mean(),2),round(diff[:,:,3].mean(),2))
                dest=WORK/'essais'/('detail%d-'%mask+r['gpu']+'.png')
                if not dest.exists():picture.save(dest)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventaire',type=Path)
    parser.add_argument('--etude',nargs='+')
    a=parser.parse_args()
    if a.inventaire:inventaire(a.inventaire)
    if a.etude:etude(a.etude)
