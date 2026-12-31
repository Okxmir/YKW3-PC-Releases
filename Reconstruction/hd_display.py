"""HD interface and typography retouches, on the resources of the game. The coordinates are given in 1× texels. Only affected cells are stored. The engine validates the geometry and content before replacing them."""
from functools import partial
from pathlib import Path
import numpy as np
from check_locations import read,entries
from drawing import Art,patch
import letters as lettres, pictograms as pictos

WIN='36de8ba0a39c1b3a'
PAD='45beca816b589dd8'
TITRES='ad16fb92dbf73ab0'
BOUTONS='9f2840c242dda948'
REPAS='548ba0be357f0acd'
POLICES={'nrm':'7f8bcf8614a9db55','sml':'ea9784a49cce8039'}

def job(h,x,y,w,a,name,replace):
    def draw(old):
        new=replace() if callable(replace) else replace
        if isinstance(new,Art):new=new.result()
        if new.shape!=old.shape:raise ValueError((name,new.shape,old.shape))
        return new
    return h,(x,y,x+w,y+a),name,draw

def font_cells(pack,stats):
    stats['polices']={}
    with (pack/'polices.yhd').open('rb') as f:
        rows=list(entries(f))
        for name,code in POLICES.items():
            r=next(r for r in rows if r[0]==int(code,16))
            old=read(f,r);proof=[]
            fresh=lettres.render(old,name,proof)
            # Project contiguous runs of occupied tiles in each row into
            # independent patches. The atlas wraps around the right edge.
            diff=np.any(old!=fresh,axis=2)
            cells=0
            remaining=diff.copy()
            for y in range(0,diff.shape[0],96):
                band=diff[y:y+96]
                active=band.reshape(len(band),-1,128).any(axis=(0,2))
                edges=np.flatnonzero(np.diff(np.r_[False,active,False])).reshape(-1,2)
                for x0,x1 in edges*128:
                    yy,xx=np.nonzero(band[:,x0:x1])
                    left,top=(int(x0+xx.min())//4)*4,(y+int(yy.min())//4*4)
                    right,bottom=(int(x0+xx.max())//4+1)*4,(y+(int(yy.max())//4+1)*4)
                    rect=np.s_[top:bottom,left:right]
                    remaining[rect]=False
                    cells+=1
                    yield job(code,left/4,top/4,(right-left)/4,(bottom-top)/4,
                              'Police '+name+' · '+str(cells),fresh[rect].copy())
            if np.any(remaining) or not np.array_equal(old[:,:,3],fresh[:,:,3]):raise ValueError(name)
            stats['polices'][name]=dict(glyphes=len(proof),zones=cells,pixels=int(diff.sum()),
              couverture_min=min(p[1] for p in proof),couverture_max=max(p[1] for p in proof))

def carreaux(color=(220,237,255),opacity=68,big=4.05,small=3.12):
    # A true periodic motif also keeps the colour in zero-alpha texels,
    # including the left and right sides of the scrolling tile.
    px=(np.arange(128)+.5)/4
    x,y=np.meshgrid(px,px)
    def motif(mid,d):
        dist=np.abs((x-mid+8)%16-8)+np.abs((y-mid+8)%16-8)
        return np.clip(.5+(d-dist)*3,0.,1.)
    a=np.full((128,128,4),(*color,0),dtype=np.uint8)
    a[:,:,3]=np.rint(opacity*np.maximum(motif(4,big),motif(12,small)))
    return a

def finitions(pack,stats):
    import bubbles as bulles
    yield from font_cells(pack,stats)
    yield from bulles.decors(WIN,job,carreaux)
    yield from bulles.defilement(job)
    import applications
    yield from applications.menu(job,PAD,TITRES,BOUTONS)
    yield from applications.controles(job,BOUTONS)
    yield from applications.economie(job)
    yield from applications.decor(job)
    import teammates as equipiers
    yield from equipiers.equipe(job)
    import techniques
    yield from techniques.commandes(job)
    yield from techniques.details(job)
    import victory as victoire
    yield from victoire.ecran(job)
    yield from victoire.extras(job)
    import currencies as devises
    yield from devises.signes(job)
    import results as resultats
    yield from resultats.repas(REPAS,job)
    book=pictos.medallium()
    yield job('f51fb260345d71e7',0,0,64,64,'Yo-kai Medallium · récompense',book)
    yield job(PAD,336,0,56,56,'Yo-kai Medallium · application',pictos.miniature(book,56,56,(1,3,50,48)))
    yield job('aba6add3340884c1',0,0,32,32,'Losanges de la fenêtre des récompenses',carreaux)
