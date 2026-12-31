"""Complete the retouches of each edition with the dial, commands and title of the book."""
import argparse,json,re,zlib
from concurrent.futures import ProcessPoolExecutor
from collections import defaultdict
import numpy as np
import zstandard as zstd
from instruments import CADRAN,RADAR,RACCOURCIS,LIVRE,MOTS,MONTRE,planches,tuiles,nom_livre
from navigation import BANDEAU,REPERES,DESTINATION,COURSE,LANGUE,MOTS as TITRES,originaux,tuiles_plan
from signs import HEADER,ROW,MAGIC,LIMIT,FILE,load_patch
from deliver import ecrire,copier,digest,PROOF
from eu_adjustments import base,fournir,verifier
from language_roles import couples,CODES,SPLIT,cle
from split import reutiliser

SOURCES=SPLIT.parent/'avant-instruments'
TRACES='retouches-eu.json'
NOMS=(CADRAN,RADAR,RACCOURCIS,LIVRE,BANDEAU)

def traduire(lg):
    found=defaultdict(set)
    for _,r,ref in couples(lg):
        if ref['gpu'] in NOMS:
            found[ref['gpu']].add(cle(r))
    if set(found)!=set(NOMS) or any(len(v)!=1 for v in found.values()):
        raise ValueError((lg,found))
    return {c:next(iter(v)) for c,v in found.items()}

def sauvegarder():
    # The previous sources are independent of the result.
    # must never stack two sets of retouches on the same area.
    pieces=json.loads((PROOF/TRACES).read_text('utf8'))
    if all('instruments' in pieces[lg] for lg in CODES):
        s=json.loads((SOURCES/TRACES).read_text('utf8'))
        for lg in CODES:
            if s[lg]['sha256']!=pieces[lg]['instruments']['source']:raise ValueError(lg)
        return
    for lg in CODES:
        src=SPLIT/'Langues'/lg/FILE
        if digest(src)!=pieces[lg]['sha256']:raise ValueError(src)
        copier(src,SOURCES/lg/FILE)
    copier(PROOF/TRACES,SOURCES/TRACES)

def composer(params):
    lg,dest=params
    src=SOURCES/lg/FILE
    res=json.loads((SOURCES/TRACES).read_text('utf8'))[lg]
    if digest(src)!=res['sha256']:raise ValueError(src)
    db=base(lg)
    liens=traduire(lg)
    cartouche=originaux(lg)
    for code in (REPERES,DESTINATION):
        k,=[v for v in db if v[0]==int(code,16)]
        liens[code]=k
    original=load_patch(src)
    donnees=src.read_bytes()
    signature,n,stride=HEADER.unpack_from(donnees)
    if signature!=MAGIC or n!=res['zones'] or stride!=ROW.size:raise ValueError(lg)
    data=bytearray(zstd.ZstdDecompressor().decompress(donnees[HEADER.size:],allow_extra_data=False))
    controle=dict(source=res['sha256'],libelles=MOTS[lg][:2],cellules=[],cadran=[])
    images={}
    for c,code in liens.items():
        key,pixels=fournir(db,code)
        # The bandeau shares the board of dialogues.
        # The reader forbids overlays.
        if (key in original)!=(c==BANDEAU) or key[4]!=4:raise ValueError((lg,c,key))
        images[c]=(key,pixels)
    def ajouter(c,x,y,nom,upright):
        key,pixels=images[c]
        part=upright.transpose(1,0,2)
        w,h,_=part.shape
        old=pixels[x:x+w,y:y+h]
        if part.dtype!=np.uint8 or old.shape!=part.shape or np.array_equal(old,part):raise ValueError((c,x,y))
        out=part.tobytes()
        data.extend(ROW.pack(*key,x,y,w,h,zlib.crc32(old.tobytes()),zlib.crc32(out)))
        data.extend(out)
        controle['cellules'].append(dict(nom=nom,texture='%016x'%key[0],rectangle=[x,y,w,h]))
    for c,x,y,nom,part in tuiles(lg):
        if int(planches(lg)[c][0],16)!=liens[c][0]:raise ValueError((lg,c,'Source différente'))
        ajouter(c,4*x,4*y,nom,part)
    for c,x,y,nom,part in tuiles_plan(lg):
        if int(cartouche[c][0],16)!=liens[c][0]:raise ValueError((lg,c,'Source de plan différente'))
        ajouter(c,4*x,4*y,nom,part)
    controle.update(cadran=MONTRE,course=COURSE,bascule=TITRES[lg],origine='Cellules 1× de la cartouche',filtre='Interpolation elliptique x4 en alpha prémultiplié')
    ajouter(LIVRE,96*4,112*4,'medallium',nom_livre(lg).result())
    ajout=len(controle['cellules'])
    if len(data)>LIMIT:raise ValueError((lg,len(data)))
    buf=HEADER.pack(MAGIC,n+ajout,ROW.size)+zstd.ZstdCompressor(level=12,write_checksum=True).compress(data)
    from local_pad import convert,render
    from cartridges import carte
    buf=convert(buf,render(carte(lg),lg))
    if len(buf)>16*1024**2:raise ValueError((lg,len(buf)))
    target=dest/'Langues'/lg/FILE
    ecrire(target,buf)
    info=verifier(db,target,n+ajout)
    if info['atlas']!=res['atlas']+len(liens)-1 or info['ecarts_hors_zone']:raise ValueError((lg,info))
    res.update(info,octets_decompresses=len(data),instruments=controle)
    if lg!='en':
        localises=2+len(LANGUE)
        res['dessins_localises']+=localises
        res['dessins_communs']+=ajout-localises
        if res['dessins_localises']+res['dessins_communs']!=res['zones']:raise ValueError(lg)
    print(lg,res['zones'],res['atlas'],res['octets'],'octets',res['sha256'],flush=True)
    return res

def executer(dossier,publier,taches):
    if not re.fullmatch(r'instruments[a-zA-Z0-9_-]+',dossier):raise ValueError(dossier)
    dest=SPLIT.parent/dossier
    if dest.is_symlink() or dest.is_junction():raise ValueError(dest)
    sauvegarder()
    for f in (SPLIT/'Commun').iterdir():reutiliser(f,dest/'Commun'/f.name)
    for lg in CODES:
        for f in (SPLIT/'Langues'/lg).iterdir():
            if f.suffix in ('.yhd','.yht','.yhv','.yvc'):reutiliser(f,dest/'Langues'/lg/f.name)
    with ProcessPoolExecutor(max_workers=taches) as executeur:
        reports=dict(zip(CODES,executeur.map(composer,[(lg,dest) for lg in CODES]),strict=True))
    data=json.dumps(reports,ensure_ascii=False,indent=2)
    ecrire(dest/TRACES,data)
    if publier:
        for lg in CODES:copier(dest/'Langues'/lg/FILE,SPLIT/'Langues'/lg/FILE)
        ecrire(PROOF/TRACES,data)
    return reports

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--dossier',default='instrumentsHD')
    p.add_argument('--publier',action='store_true')
    p.add_argument('--taches',type=int,default=3)
    a=p.parse_args()
    executer(a.dossier,a.publier,a.taches)
