"""Icon of the Yo-kai Pad's search notice, cut into original data. The transparent cell is enlarged in alpha premultiplemented alone. No entry of this path of calculation comes from an already enlarged texture."""
from functools import lru_cache
import hashlib
import numpy as np
from PIL import Image
from cartridges import onglet,carte,orienter
from unpack import open_image

PLANCHE='45beca816b589dd8'
ZONE=(56,112,112,168)
TAILLE=(224,224)

@lru_cache(maxsize=5)
def original(lg):
    lg=__import__('os').environ['Y3_LANGUAGE']
    nom='data/menu/mm_top_d00_'+lg+'.xa/002.xi'
    r,=[s for s in onglet(lg) if s['name']==nom and s['archive']=='yw_lg_'+lg+'.fa' and s['level']==0]
    with (carte(lg)/'tiles.bin').open('rb') as f:
        if (r['w'],r['h'],r['fmt'])!=(512,256,4) or orienter(f,r)!=PLANCHE:raise ValueError(nom)
        raw=open_image(f,r).crop(ZONE)
    if raw.mode!='RGBA' or raw.size!=(56,56) or raw.getbbox()!=(4,1,51,52):raise ValueError(nom)
    return raw

def agrandi(lg):
    # The cutting takes place before the calculation of the Lanczos weights in order to exclude
    # pixels from nearby applications. No painting step.
    return original(lg).convert('RGBa').resize(TAILLE,Image.Resampling.LANCZOS).convert('RGBA')

def cellule(lg):
    return np.array(agrandi(lg),dtype=np.uint8)

def preuve(lg):
    brut=original(lg)
    return dict(planche=PLANCHE,nom='data/menu/mm_top_d00_'+lg+'.xa/002.xi',
                region=ZONE,source=brut.size,cible=TAILLE,filtre='Lanczos x4 en alpha prémultiplié',
                original_rgba=hashlib.sha256(brut.tobytes()).hexdigest(),
                agrandi_rgba=hashlib.sha256(agrandi(lg).tobytes()).hexdigest())
