"""Constitute the private repository, independent of ZIP. Hatch each item before publication."""
import argparse, shutil, os, time, hashlib
from pathlib import Path
from editions import CODES,SPLIT
from deliver import ecrire,digest,ROOT

CAT=ROOT/'Reconstruction/config/Packs.txt'
def noms(lg):
    return ['Traduction.yhd','Enseignes.yhp']+['yw3_evop_0103_'+lg+ext for ext in ('.yhv','.yht','.yvc')]

def dossier(p):
    p.mkdir(parents=True,exist_ok=True)
    if p.is_symlink() or p.is_junction() or not p.is_dir():raise ValueError(p)

def poser(src,dest,sha,remplacer=False):
    if dest.exists():
        if dest.is_symlink() or not dest.is_file():raise ValueError(dest)
        if src.stat().st_size==dest.stat().st_size and digest(dest)==sha:return
        if not remplacer:raise FileExistsError('Contenu différent, conservation de '+str(dest))
    part=dest.with_name(dest.name+'.'+str(time.time_ns())+'.part')
    with src.open('rb') as f,part.open('xb') as g:
        shutil.copyfileobj(f,g,4*1024*1024)
        g.flush()
        os.fsync(g.fileno())
    if src.stat().st_size!=part.stat().st_size or digest(part)!=sha:raise ValueError(part)
    if dest.exists():
        base=dest.parent if dest.name=='Catalogue-HD.txt' else dest.parents[1]
        archive=base/'Versions'/str(time.time_ns())/dest.parent.name
        dossier(archive)
        os.link(dest,archive/dest.name)
    part.replace(dest)

def creer(depot=None,preparer=False,actualiser=False):
    if depot:dossier(depot)
    if preparer and not depot:raise ValueError('Indicate the destination of language files.')
    rows=[]
    for lg in CODES:
        src=SPLIT/'Langues'/lg
        if depot:dossier(depot/lg)
        size=0
        for n in noms(lg):
            if preparer and n.endswith('.yhp'):continue
            f=src/n
            if f.is_symlink() or not f.is_file() or f.stat().st_size<16:raise ValueError(f)
            sha=digest(f)
            if depot:poser(f,depot/lg/n,sha,actualiser)
            rows.append('\t'.join((lg,n,str(f.stat().st_size),sha))+'\n')
            size+=f.stat().st_size
            print(lg,n,sha[:12],flush=True)
        print(lg,'octets',size,flush=True)
    if preparer:return
    if len(rows)!=25:raise ValueError('Incomplete catalogue')
    ecrire(CAT,''.join(rows))
    if depot:
        # Metadata is never trusted by the launcher. Only the copy embedded in the EXE is used.
        poser(CAT,depot/'Catalogue-HD.txt',digest(CAT),actualiser)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--depot',type=Path)
    ap.add_argument('--preparer',action='store_true',help='Préparer uniquement les textures, le film et les index')
    ap.add_argument('--actualiser',action='store_true',help='Archiver la révision précédente du dépôt avant remplacement')
    a=ap.parse_args()
    creer(a.depot,a.preparer,a.actualiser)
