"""Index of the five official editions. No user filename is assumed."""
from pathlib import Path
import csv, hashlib, json, os, re, struct, time
from collections import Counter
import numpy as np
from codec import ROOT,WORK,tex_hash
import extract as extraire
import textures as tx

from cartridges import ED,CODES,SPLIT,DEPOT,carte,identifier,reperer

def brut(r):return r['hash'],r['w'],r['h'],r['fmt']
def cle(r):return int(r['gpu'],16),1<<(r['h']-1).bit_length(),1<<(r['w']-1).bit_length(),r['fmt']
def onglet(lg):
    base=carte(lg)
    with (base/'analyses/textures.tsv').open(encoding='utf8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            for k in ('w','h','fmt','offset','size','copies','level'):r[k]=int(r[k])
            yield r

def orienter(f,r):
    f.seek(r['offset'])
    raw=f.read(r['size'])
    if tex_hash(raw)!=r['hash']:raise OSError(r['name'])
    w,h=r['w'],r['h']
    W,H=1<<(w-1).bit_length(),1<<(h-1).bit_length()
    data=np.frombuffer(raw,'u1').reshape(h//8,w//8,-1).transpose(1,0,2)
    if (w,h)!=(W,H):
        padded=np.zeros((W//8,H//8,data.shape[2]),np.uint8)
        padded[:w//8,:h//8]=data
        data=padded
    return tex_hash(data.tobytes())

def indexer():
    print('Index of editions',flush=True)
    ref={brut(r):r['gpu'] for r in tx.candidates().values()}
    pool=dict(ref)
    for lg in CODES:
        dest=DEPOT/lg/'identifiants.tsv'
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():continue
        tmp=dest.with_suffix('.tmp')
        unique=set()
        with (carte(lg)/'tuiles.bin').open('rb') as f, tmp.open('x',encoding='utf8',newline='') as out:
            for i,r in enumerate(onglet(lg)):
                bid=brut(r)
                if bid not in pool:pool[bid]=orienter(f,r)
                r['gpu']=pool[bid]
                key=cle(r)
                if key in unique:raise ValueError('Clé dupliquée '+lg+str(key))
                unique.add(key)
                out.write(str(i)+'\t'+r['hash']+'\t'+r['gpu']+'\n')
        tmp.rename(dest)
        print(lg,len(unique),flush=True)

def index(lg):
    result={}
    with (DEPOT/lg/'identifiants.tsv').open(encoding='utf8') as f:
        for i,(r,line) in enumerate(zip(onglet(lg),f,strict=True)):
            j,raw,code=line.strip().split('\t')
            if int(j)!=i or raw!=r['hash']:raise ValueError('Index obsolète '+lg)
            r['gpu']=code
            result[cle(r)]=r
    return result

def commun():
    k=None
    for lg in CODES:
        obj=index(lg)
        k=set(obj) if k is None else k.intersection(obj)
    return k

def inputs(lg):
    import inventory as inv
    d=carte(lg)
    if lg=='en': raise ValueError('Initial processing provides English indexes')
    c=d/'extrait/romfs'
    ix=d/'analyses'
    inv.EXTRACT=extraire.EXTRACT=c
    inv.ANALYSIS=extraire.ANALYSIS=ix
    extraire.RAW=d/'tuiles.bin'
    extraire.INDEX=ix/'textures.tsv'
    if not (ix/'index.json').exists():inv.scan()
    if json.loads((ix/'index.json').read_text())['errors']:raise ValueError(lg)
    if not extraire.INDEX.exists():extraire.main()
    if json.loads((ix/'extraction.json').read_text())['errors']:raise ValueError(lg)

def traductions():
    from ai import Anime
    indexer()
    commons=commun()
    start=time.monotonic()
    net=Anime()
    for lg in CODES[1:]:
        data=index(lg)
        subset={k:r for k,r in data.items() if k not in commons}
        d=carte(lg)
        tx.ANALYSIS=d/'analyses'
        tx.RAW=d/'tuiles.bin'
        dest=d/'textures'
        dest.mkdir(exist_ok=True,parents=True)
        print(lg,len(subset),Counter(r['cat'] for r in subset.values()),flush=True)
        tx.enhance('Traduction',subset,net,dest,4,start)
    print('Temps',round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['inventaire','index','textures'])
    action=parser.parse_args().action
    if action=='inventaire':
        for lg in CODES[1:]:inputs(lg)
    elif action=='index':indexer()
    else:traductions()
