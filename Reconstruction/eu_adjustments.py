"""Compose the editing of the four editions from the atlases of each cartridge. Common patches are identical if and only if the drawing is the same. Each surface is checked against the HD base of the right language."""
from language_roles import *
from signs import load_patch,load_pixels,apply_patch
import numpy as np
from deliver import PROOF
ref=json.loads((PROOF/'enseignes.json').read_text('utf8'))['planches']
def correspond(lg):
    db={r['gpu']:r for r in index(lg).values()}
    names=defaultdict(set)
    for n,r,e in couples(lg):names[e['gpu']].add(r['gpu'])
    return {entry['empreinte']:[db[b] for b in sorted(names.get(entry['empreinte'],{entry['empreinte']})) if b in db] for entry in ref}
def raw(f,r):
    return np.array(extraire.open_image(f,r)).astype(np.int16)

import zlib,zstandard as zstd
from signs import HEADER,ROW,MAGIC,LIMIT,entries,FILE
from deliver import ecrire,digest
from concurrent.futures import ProcessPoolExecutor
from eu_backgrounds import valider,limites,dessiner,mots_objets
def ajouts(lg,tab,patch):
    eng=base('en')
    def item(code):
        key,= [key for key in eng if key[0]==code]
        k,px=fournir(eng,key)
        apply_patch(px,patch.get(k,[]))
        return px.transpose(1,0,2)
    def cible(code):
        found={cle(r) for name,r,e in couples(lg) if e['gpu']==code}
        k,=found
        return fournir(tab,k)
    legende,service=mots_objets(lg,item(0xda0db3d8a03f6c4a),item(0x45beca816b589dd8),item(0x9f2840c242dda948))
    for code,x,y,art in [('9f2840c242dda948',832,480,legende),('d69531203f08d314',0,876,service)]:
        key,src=cible(code)
        section=art.transpose(1,0,2)
        w,h,_=section.shape
        old=src[x:x+w,y:y+h]
        if section.shape!=old.shape or np.array_equal(old,section):raise ValueError(code)
        out=section.tobytes()
        yield ROW.pack(*key,x,y,w,h,zlib.crc32(old.tobytes()),zlib.crc32(out))+out

def base(lg):
    db={}
    for fn in [*sorted((SPLIT/'Commun').glob('*.yhd')),SPLIT/'Langues'/lg/'Traduction.yhd']:
        with fn.open('rb') as binary:
            for row in entries(binary):
                code=row[:4]
                if code in db:raise ValueError(('Collision',code))
                db[code]=(fn,row)
    return db
def fournir(db,code):
    fn,row=db[code]
    with fn.open('rb') as f:return row[:5],load_pixels(f,row)
def verifier(db,file,compte):
    parts=load_patch(file)
    n=diff=total=relus=0
    for clef,blocs in parts.items():
        key,pix=fournir(db,clef[:4])
        if key!=clef:raise ValueError((key,clef))
        copy=pix.copy()
        apply_patch(copy,blocs)
        mask=np.zeros(pix.shape[:2],bool)
        for x,y,_,a in blocs:
            w,h,_=a.shape
            mask[x:x+w,y:y+h]=True
            n+=1
        d=np.any(copy!=pix,axis=2)
        if np.any(d&~mask):raise ValueError(clef)
        relus+=mask.size
        total+=int(mask.sum())
        diff+=int(d.sum())
    if n!=compte:raise ValueError((n,compte))
    return dict(atlas=len(parts),zones=n,pixels_dans_les_zones=total,pixels_relus=relus,
                pixels_modifies=diff,ecarts_hors_zone=0,octets=file.stat().st_size,sha256=digest(file))
def identiques(a,b):
    if a.shape!=b.shape:return False
    return np.array_equal(a[:,:,3],b[:,:,3]) and not np.any((a[:,:,:3]!=b[:,:,:3])&(a[:,:,3:]>0))
def fabriquer(lg):
    if lg not in CODES[1:]:raise ValueError(lg)
    valider()
    rows=correspond(lg)
    eng={r['gpu']:r for r in index('en').values()}
    original=load_patch(SPLIT/'Langues/en'/FILE)
    source={'%016x'%key[0]:val for key,val in original.items()}
    tab=base(lg)
    result=bytearray()
    dest=SPLIT/'Langues'/lg/FILE
    cache={}
    compte=redessins=reprises=0
    restants=[]
    with (WORK/'tuiles.bin').open('rb') as f,(carte(lg)/'tuiles.bin').open('rb') as g:
        for i,m in enumerate(ref):
            h=m['empreinte']
            if not rows[h]:raise ValueError((lg,i,h))
            for r in rows[h]:
                code=r['gpu']
                key,pixels=fournir(tab,cle(r))
                if h!=code:
                    a=raw(f,eng[h]);b=raw(g,r)
                    if a.shape!=b.shape:raise ValueError((i,code,a.shape,b.shape))
                for j,(z,(sx,sy,oldcrc,ancien)) in enumerate(zip(m['zones'],source[h],strict=True)):
                    rect=z['rectangle']
                    if [sx,sy,sx+ancien.shape[0],sy+ancien.shape[1]]!=rect:raise ValueError((i,j,h,rect))
                    x,y,u,v=limites(lg,i,j,rect) if h!=code else rect
                    if (code,x,y,u,v) in cache:continue
                    cache[(code,x,y,u,v)]=(i,j)
                    base_area=pixels[x:u,y:v]
                    meme=h==code
                    if not meme:
                        region=np.s_[y//4:v//4,x//4:u//4]
                        meme=([x,y,u,v]==rect and identiques(a[region],b[region]))
                    # Shared button shells, letters A/B/X/Y and controller arrows.
                    # Some editions use a slightly different original colour palette.
                    if meme or (i,j)==(4,3) or (lg=="it" and (i,j) in ((12,38),(14,50))) or (i==8 and (j<=10 or j==64 or j==63 and lg!='es')):
                        section=ancien
                        reprises+=1
                    else:
                        upright=dessiner(lg,i,j,base_area.transpose(1,0,2))
                        if upright is None:
                            restants.append([i,j,z['libelle']])
                            continue
                        section=upright.transpose(1,0,2)
                        redessins+=1
                    if section.shape!=base_area.shape or section.dtype!=np.uint8:
                        raise ValueError((i,j,section.shape,base_area.shape))
                    if not np.any(section!=base_area):raise ValueError((i,j,'identique'))
                    out=section.tobytes()
                    result.extend(ROW.pack(*key,x,y,u-x,v-y,zlib.crc32(base_area.tobytes()),zlib.crc32(out)))
                    result.extend(out)
                    compte+=1
            if i in (0,10,19,37,51):print(lg,i,compte,redessins,'tracés',len(result),flush=True)
    for piece in ajouts(lg,tab,original):
        result.extend(piece)
        redessins+=1;compte+=1
    if compte!=redessins+reprises or len(result)>LIMIT:raise ValueError((lg,len(result),LIMIT))
    buf=HEADER.pack(MAGIC,compte,ROW.size)+zstd.ZstdCompressor(level=12,write_checksum=True).compress(result)
    if len(buf)>16*1024**2:raise ValueError(('Taille',len(buf)))
    ecrire(dest,buf)
    controle=verifier(tab,dest,compte)
    controle.update(octets_decompresses=len(result),dessins_localises=redessins,
                    dessins_communs=reprises,conserves_en_super_resolution=restants)
    print(lg,controle,flush=True)
    return controle
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--taches',default=3,type=int)
    parser.add_argument('langue',nargs='*')
    args=parser.parse_args()
    codes=args.langue or CODES[1:]
    with ProcessPoolExecutor(max_workers=args.taches) as executeur:
        rapports=dict(zip(codes,executeur.map(fabriquer,codes),strict=True))
    if set(codes)==set(CODES[1:]):
        rapports['en']=verifier(base('en'),SPLIT/'Langues/en'/FILE,sum(len(m['zones']) for m in ref))
        ecrire(PROOF/'retouches-eu.json',json.dumps(rapports,ensure_ascii=False,indent=2))
