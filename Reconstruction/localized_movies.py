"""Treat only the specific opening for each edition after control of the seven common films."""
import time, json, hashlib, argparse
from types import SimpleNamespace
from pathlib import Path
from editions import CODES, carte, DEPOT, tex_hash
from movies import probe, frames, split
import timeline as chronologie

def titre(lg):return 'yw3_evop_0103_'+lg
def verifier(lg):
    source=carte(lg)/'extrait/romfs/mov'
    ref=carte('en')/'extrait/romfs/mov'
    autres={p.name for p in ref.glob('*.moflex') if p.stem!=titre('en')}
    if {p.name for p in source.glob('*.moflex')} != autres|{titre(lg)+'.moflex'} or len(autres)!=7:
        raise ValueError('Liste de films inattendue '+lg)
    def digest(p):
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    for nom in sorted(autres):
        if digest(source/nom)!=digest(ref/nom):raise ValueError(nom)
    return source

def empreintes(lg):
    d=carte(lg)
    src=verifier(lg)
    dest=d/'textures'
    index=d/'analyses'
    nom=titre(lg)
    path=src/(nom+'.moflex')
    info=probe(path)
    keys=[]
    for i,b in enumerate(frames(path,info)):
        keys.append(' '.join(tex_hash(x) for parts in split(b,info['height']) for x in parts))
    info['unique']=len(set(keys))
    def write(p,b):
        if p.exists():
            if p.read_bytes()!=b:raise ValueError('Index différent '+str(p))
        else:
            with p.open('xb') as f:f.write(b)
    write(index/(nom+'.frames'),('\n'.join(keys)+'\n').encode())
    write(index/'mobiclip.json',json.dumps({nom:info},indent=2).encode())
    chronologie.EXTRACT=src.parent
    chronologie.ANALYSIS=index
    chronologie.build(nom,info,dest)
    original=(carte('en')/'analyses'/(titre('en')+'.frames')).read_text().splitlines()
    print(lg,info,'identiques à la même position',sum(a==b for a,b in zip(keys,original)),flush=True)

def traitement(lg,net):
    import cutscenes as cine
    d=carte(lg)
    cine.EXTRACT=d/'extrait/romfs'
    cine.ANALYSIS=d/'analyses'
    nom=titre(lg)
    info=json.loads((cine.ANALYSIS/'mobiclip.json').read_text())[nom]
    args=SimpleNamespace(sortie=d/'textures',cpu=4,qualite=95,force=.85,batch=4)
    cine.build(nom,info,net,args)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--index',action='store_true')
    p.add_argument('--images',action='store_true')
    p.add_argument('langues',nargs='*')
    args=p.parse_args()
    codes=args.langues or CODES[1:]
    if any(lg not in CODES[1:] for lg in codes):raise ValueError('Improper editing')
    if args.index:
        for lg in codes:empreintes(lg)
    if args.images:
        from ai import Anime
        net=Anime()
        for lg in codes:traitement(lg,net)
