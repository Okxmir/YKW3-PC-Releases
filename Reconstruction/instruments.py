"""Deterministic expansion of the four exploration commands. The sources are the three 1× boards of the language played. No model or font is involved in processing the commands or dial."""
from functools import lru_cache
import numpy as np
from resampling import agrandir
from editions import onglet,carte,orienter
from extract import open_image

CADRAN='3c24a5654947aa87'
RADAR='9d29518f002ec449'
RACCOURCIS='db1482cb57756bda'
LIVRE='60bec849523583d9'
MOTS={'en':('Search','Medallium'),'fr':('Chercher','Médallium'),'it':('Lente','Medaglium'),
      'de':('Suche','Medallium'),'es':('Lente','Medálium')}
# The rectangles are readings of the 3DS, not elements to be redesigned.
MONTRE=(
    (0,22,50,50),(49,0,8,24),(64,0,34,34),(64,34,34,34),
    (51,32,12,12),(51,45,12,12),(51,58,12,12),(54,25,4,5),(60,25,4,5),
    (1,83,21,21),(71,85,12,12),(32,72,12,12),(44,72,12,12),(57,72,12,12),(70,72,12,12),
    (32,84,12,12),(44,84,12,12),(57,84,12,12),(34,98,15,15),(29,113,12,15),
    (51,98,17,15),(43,113,17,15),(71,98,15,15),(62,113,15,15))
COMMANDES=(
    (RADAR,0,0,48,48,'radar'),(RACCOURCIS,0,24,48,48,'pad'),
    (RACCOURCIS,144,24,48,48,'pad-alternatif'),(RACCOURCIS,192,24,48,48,'recherche'),
    (RACCOURCIS,240,29,9,9,'commande-y'),(RACCOURCIS,48,72,48,48,'radar-vert'))

@lru_cache(maxsize=5)
def planches(lg):
    fichiers={f'data/menu/rpg_common00_{lg}.xa/002.xi':CADRAN,
              f'data/menu/mm_icon_{lg}.xa/008.xi':RADAR,
              f'data/menu/mm_icon_{lg}.xa/004.xi':RACCOURCIS}
    src={}
    with (carte(lg)/'tuiles.bin').open('rb') as f:
        for r in onglet(lg):
            if r['level']!=0 or r['archive']!='yw_lg_'+lg+'.fa' or r['name'] not in fichiers:continue
            ref=fichiers[r['name']]
            if ref in src:raise ValueError(r['name'])
            code=orienter(f,r)
            img=open_image(f,r)
            if img.mode!='RGBA' or img.size!={CADRAN:(128,128),RADAR:(64,64),RACCOURCIS:(256,256)}[ref]:
                raise ValueError((lg,r['name']))
            src[ref]=(code,img)
    if src.keys()!=set(fichiers.values()):raise ValueError('Planches absentes '+lg)
    return src

def cellule(img,x,y,w,h):
    if x<0 or y<0 or x+w>img.width or y+h>img.height:raise ValueError(x,y,w,h)
    return agrandir(img.crop((x,y,x+w,y+h)))

def tuiles(lg):
    source=planches(lg)
    # Include all board to keep other grades as well
    # Resize each moving part in isolation so as not to be used as a watch.
    # not let the colors of a neighbouring element enter its edges.
    _,original=source[CADRAN]
    face=agrandir(original)
    for x,y,w,h in MONTRE:
        face.paste(cellule(original,x,y,w,h),(4*x,4*y))
    # The race gauge shares the watch board.
    from navigation import COURSE,jauge
    for x,y,w,h in COURSE:
        face.paste(jauge(original,x,y,w,h),(4*x,4*y))
    yield CADRAN,0,0,'montre',np.array(face)
    for code,x,y,w,h,nom in COMMANDES:
        yield code,x,y,nom,np.array(cellule(source[code][1],x,y,w,h))

def nom_livre(lg):
    # The title of the Medallium is another board, unrelated to the commands.
    from drawing import Art
    from eu_labels import badge
    from eu_backgrounds import largeur
    t=Art(120,20)
    label=MOTS[lg][1]
    w=min(108,largeur(label)*14.48)
    return badge(t,[(label,(3.12,2.81,w,13.63))],rim=1.31)
