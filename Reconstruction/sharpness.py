"""Compare each image to its source after returning to the initial grid. The report is used to find areas to examine. No threshold judge the style."""
import csv
import numpy as np

def mesures(img,ary,r,factor):
    # Independently inspect coverage, colour and edges on visible source pixels.
    # Work in the presence of alpha on both grids; ignore invisible bleed colour.
    alpha=img[...,3]
    present=alpha>128
    d=np.abs(ary.astype(np.int16)-img)
    v=d[present,:3]
    cov=float(d[...,3].mean())
    rel=abs(int(alpha.sum())-int(ary[...,3].sum())) / max(255,int(alpha.sum()))
    mae=float(v.mean()) if v.size else None
    original=actual=N=0
    if mae is not None:
        for axis in (0,1):
            t=np.diff(img[...,:3].astype(np.int16),axis=axis)
            delta=np.max(np.abs(t),axis=2)
            sel=delta>46
            if axis:sel&=present[:,1:] & present[:,:-1]
            else:sel&=present[1:] & present[:-1]
            count=int(sel.sum())
            if not count:continue
            u=np.diff(ary[...,:3].astype(np.int16),axis=axis)
            original+=int(delta[sel].sum())
            actual+=int(np.max(np.abs(u[sel]),axis=1).sum())
            N+=count
    return dict(categorie=r['cat'],gpu=r['gpu'],w=r['w'],h=r['h'],facteur=factor,
        visible=int(present.sum()),alpha_mae=round(cov,5),variation_couverture=round(rel,6),
        rgb_mae=round(mae,5) if mae is not None else None,
        pixels_ecart_48=int((np.max(v,axis=1)>48).sum()) if v.size else 0,
        nombre_bords=N,bords=round(actual/original,5) if original else None)

def enregistrer(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
