"""Upgrade the only local facility. Never touch profiles."""
from pathlib import Path
import json
from deliver import DIST,PROOF,WORK,ROOT,ecrire,digest
from editions import CODES,SPLIT
from split import reutiliser
from catalog import CAT,noms

def catalogue(lg):
    vals=[r.split('\t')for r in CAT.read_text('ascii').splitlines() if r.startswith(lg+'\t')]
    if len(vals)!=5 or [r[1] for r in vals]!=noms(lg):raise ValueError('Inventaire des packs '+lg)
    return vals

def commun(root=DIST):
    dest=root/'HD'/'Commun'
    src=sorted((SPLIT/'Commun').iterdir())
    if len(src)!=32 or any(not p.is_file() or p.is_symlink() or p.suffix not in ('.yhd','.yhv','.yht','.yvc')
                           or '_0103_' in p.name for p in src):raise ValueError('The common file is different.')
    if dest.exists() and (dest.is_symlink() or dest.is_junction() or set(p.name for p in dest.iterdir())-set(p.name for p in src)):
        raise ValueError(dest)
    for p in src:reutiliser(p,dest/p.name)
    return dest

def locale(lg,root=DIST):
    if lg not in CODES:raise ValueError(lg)
    content=[]
    for _,name,n,sha in catalogue(lg):
        src=SPLIT/'Langues'/lg/name
        if src.stat().st_size!=int(n) or digest(src)!=sha:raise ValueError(src)
        content.append((src,sha))
    dest=root/'HD'/'Langues'/lg
    if dest.is_symlink() or dest.is_junction():raise ValueError(dest)
    receipt=''
    for src,sha in content:
        f=dest/src.name
        reutiliser(src,f)
        # Unix nanoseconds to System.DateTime ticks from 0001-01-01 (UTC).
        ticks=621355968000000000+f.stat().st_mtime_ns//100
        receipt+=f'{sha} {ticks} {f.name}\n'
    ecrire(dest/'installe.txt',receipt)
    return dest

def migrer():
    # ALZP is already installed. No other locale is staged for this profile.
    if not (DIST/'HD/Enseignes.yhp').exists():raise FileNotFoundError('This migration requires the existing English facility.')
    locale('en')
    commun()
    print('Installation of the base and preservation of the local English package.')
if __name__=='__main__':migrer()
