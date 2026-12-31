"""Process each expression with the pixels of its own portrait around the face. The XPVB coordinates are used to assemble the drawing before the filter, then to redo it for the game. The animations, their indexes and the format of the pack remain intact."""
import argparse, mmap, struct
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from inventory import xpck
from codec import EXTRACT, arc_index, expand

def geometrie(pack):
    b=pack.get('000.pvb',b'')
    if b[:4]!=b'XPVB':return [],[]
    # Whisper and Jibanyan have an extra still (001.xi), but one XPVB
    # table. Its PBI poses still address the entire first, animated sheet.
    if '001.xi' in pack and '001.pvb' in pack:return [],[]
    start,header,offset,step,n=struct.unpack_from('<4HI',b,4)
    if (start,header,offset,step)!=(16,40,52,20) or n%4 or not n:return [],[]
    points=np.frombuffer(expand(b[offset:]),'<f4')
    if points.size!=n*5 or not np.isfinite(points).all() or np.any(np.round(points)!=points):return [],[]
    quads=points.reshape(-1,4,5).astype('int32')
    rects=[]
    for p in quads:
        x,y,_,u,v=p[0]
        w,h=p[3,3:]-p[0,3:]
        if w<=0 or h<=0 or not np.array_equal(p[3,:2]-p[0,:2],(w,h)):return [],[]
        if not np.all(p[:,3:]-p[0,3:]==p[:,:2]-p[0,:2]):return [],[]
        rects.append(tuple(map(int,(x,y,u,v,w,h))))
    if '001.xi' in pack:
        if '000.xi' not in pack or len(pack['000.xi'])<20:return [],[]
        width,height=struct.unpack_from('<HH',pack['000.xi'],16)
        if any(u<0 or v<0 or u+w>width or v+h>height for x,y,u,v,w,h in rects):return [],[]
    seq=[]
    for name in sorted(pack):
        if not name.endswith('.pbi'):continue
        t=pack[name]
        if len(t)!=28 or t[:4]!=b'XPVI':return [],[]
        ids=struct.unpack_from('<6H',t,16)
        k=ids[0]
        if k%4 or k>=n or ids!=(k,k+2,k+1,k+3,k+1,k+2):return [],[]
        seq.append(k//4)
    return rects,seq

def associations(rects,seq):
    """The game issues an expression then the matching body, sometimes at
    non-zero offsets. Only pair nested sprites from the same texture."""
    groups=defaultdict(list)
    for i,rec in enumerate(rects):
        x,y,u,v,w,h=rec
        if not (10<=w<=99 and 10<=h<=92) or u<0 or v<0:continue
        exact=set()
        for k,q in zip(seq,seq[1:]):
            if k!=i or q==i:continue
            a,b,c,d,p,r=rects[q]
            if p<58 or r<62 or p<1.10*w or r<1.12*h:continue
            if a>x or b>y or x+w>a+p or y+h>b+r or c<0 or d<0:continue
            if u<c+p and c<u+w and v<d+r and d<v+h:continue
            exact.add(q)
        if len(exact)!=1:continue
        body=rects[next(iter(exact))]
        a,b=body[:2]
        item=(x-a,y-b,u,v,w,h)
        if item not in groups[body]:groups[body].append(item)
    return groups

def index():
    result={}
    with (EXTRACT/'yw_a.fa').open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_COPY) as m:
        for path,pos,size in arc_index(m):
            if '/menu/bustup/' not in path or m[pos:pos+4]!=b'XPCK':continue
            files={name:m[k:k+n] for name,k,n in xpck(m,pos,size)}
            rects,seq=geometrie(files)
            groups=associations(rects,seq)
            if groups:result[path+'/000.xi']=groups
    return result

def area(im,x,y,w,h,k=1):
    return im[y*k:(y+h)*k,x*k:(x+w)*k]

def assembler(back,cut,x,y):
    # The fully opaque face masks often end a pixel inside the chin.
    # Their alpha is a storage mask, not the silhouette of the face.
    # Compose at source resolution before the model and the alpha filter,
    # including every transparent notch at the edges of the mouth.
    from PIL import Image
    h,w=cut.shape[:2]
    frame=back.copy()
    under=area(frame,x,y,w,h)
    if np.any(under[:,:,3]) and not np.all(cut[:,:,3]==255):
        shown=Image.alpha_composite(Image.fromarray(under),Image.fromarray(cut))
        under[:]=np.asarray(shown)
    else:
        under[:]=cut
    return frame

def process(groups,img,dst,k,net,strength,rule,counts):
    origin=np.asarray(img)
    total=0
    for (_,_,bu,bv,bw,bh),poses in groups.items():
        if bu<0 or bv<0:continue
        back=area(origin,bu,bv,bw,bh)
        if back.shape!=(bh,bw,4):continue
        # A flush neighbour (often the red face beneath Jibanyan) leaks
        # through two HD alpha samples when the entire sheet is filtered.
        # Rerender the body in isolation. Keep the centre unchanged so the
        # facial poses retain their registered edges and animation timing.
        if (bu or bv or bu+bw<origin.shape[1] or bv+bh<origin.shape[0]):
            isolated=net.textures([back.copy()],k,strength,'art',True,[rule])[0]
            base=area(dst,bu,bv,bw,bh,k)
            if isolated.shape!=base.shape:raise ValueError(('Cadre',isolated.shape,base.shape))
            outer=np.zeros(base.shape[:2],dtype=bool)
            pad=2*k
            if bu:outer[:,:pad]=True
            if bv:outer[:pad]=True
            if bu+bw<origin.shape[1]:outer[:,-pad:]=True
            if bv+bh<origin.shape[0]:outer[-pad:]=True
            # Empty transparent zones stay completely clear up to the
            # boundary, even if the adjacent expression is fully opaque.
            from PIL import Image,ImageFilter
            clear=np.asarray(Image.fromarray(back[...,3]).filter(ImageFilter.MaxFilter(5)))==0
            empty=outer&np.repeat(np.repeat(clear,k,axis=0),k,axis=1)
            counts['bavures_retires']+=int(np.sum((base[:,:,3]>0)&empty))
            base[outer]=isolated[outer]
            base[empty,3]=0
            counts['cadres_isoles']+=1
        revisions=set()
        jobs=[]
        for x,y,u,v,w,h in poses:
            cut=area(origin,u,v,w,h)
            if cut.shape!=(h,w,4) or not np.any(cut[:,:,3]):continue
            if u<bu+bw and u+w>bu and v<bv+bh and v+h>bv:continue
            frame=assembler(back,cut,x,y)
            if np.any((area(back,x,y,w,h)[:,:,3]>0)&(cut[:,:,3]<255)):
                counts['masques_joins']+=1
            jobs.append((x,y,u,v,w,h,frame))
        batch=max(1,min(24,380000//((bw+36)*(bh+36))))
        for j in range(0,len(jobs),batch):
            rows=jobs[j:j+batch]
            frames=net.textures([r[-1] for r in rows],k,strength,'art',True,[rule]*len(rows))
            for (x,y,u,v,w,h,_),hd in zip(rows,frames,strict=True):
                target=area(dst,u,v,w,h,k)
                src=area(hd,x,y,w,h,k)
                if src.shape!=target.shape:raise ValueError((x,y,u,v,w,h))
                # With a fully opaque source on both sides, the boundary should
                # never show background colour under the sprite.
                a=area(back,x,y,w,h)[:,:,3]
                if not a.any() and (x,y,w,h) not in revisions:
                    # Some bodies have a rectangular aperture. Feed its framing
                    # hair and neck through the same filter as the first pose,
                    # then restore the empty area to keep all later poses usable.
                    revisions.add((x,y,w,h))
                    frame=area(dst,bu,bv,bw,bh,k)
                    left,top=(x-6)*k,(y-6)*k
                    right,bottom=(x+w+6)*k,(y+h+6)*k
                    b=frame[max(0,top):bottom,max(0,left):right]
                    saved=area(frame,x,y,w,h,k).copy()
                    b[:]=hd[max(0,top):bottom,max(0,left):right]
                    centre=area(frame,x,y,w,h,k)
                    centre[:]=saved
                    centre[:,:,3]=0
                    counts['ouvertures']+=1
                counts['tuiles_expression']+=1
                total+=1
                target[:]=src
    if total:counts['atlas_recomposes']+=1
    return total

def pilote(dest,selection):
    from ai import Anime
    from textures import candidates,RAW,open_image,choose
    from fidelity import choix
    from PIL import Image
    if dest.exists():raise FileExistsError(dest)
    dest.mkdir(parents=True)
    records=index()
    net=Anime()
    rules=choix()
    stats=Counter()
    print('Sheets with face layers',len(records))
    with RAW.open('rb') as f:
        for key,r in candidates().items():
            if r['gpu'] not in selection or r['name'] not in records:continue
            im=open_image(f,r)
            rule=rules.get((r['gpu'],r['w'],r['h']),0)
            k,strength,kind=choose(r)
            pixels=net.textures([im],k,strength,kind,True,[rule])[0]
            print(r['gpu'],r['name'],process(records[r['name']],im,pixels,k,net,strength,rule,stats))
            file=dest/f"{key[0]:016x}_{key[1]}x{key[2]}_f{key[3]}.png"
            Image.fromarray(np.rot90(pixels).copy()).save(file)
    print(dict(stats))
    if len(list(dest.glob('*.png')))!=len(selection):raise ValueError('Incomplete driver')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dossier',type=Path)
    p.add_argument('atlas',nargs='+')
    options=p.parse_args()
    pilote(options.dossier,options.atlas)
