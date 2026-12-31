"""Prepare a private read-only index. Never write into game data or HD packs."""
import hashlib, json, os, sys, shutil, ctypes
from pathlib import Path

base = Path(__file__).resolve().parent
game = Path(sys.argv[1]).absolute()
ssd = base.parents[1]/'YoKaiWatch3'/'HD'
cache = base/'Cache'
cache.mkdir(exist_ok=True)
kernel = ctypes.WinDLL("kernel32")
kernel.GetCurrentProcess.restype = ctypes.c_void_p
kernel.SetPriorityClass(ctypes.c_void_p(kernel.GetCurrentProcess()), 0x00100000) # background IO

def stamp(p):
    a = p.stat()
    return a.st_size, a.st_mtime_ns

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()

def copy_checked(p, expected=None):
    n,t=stamp(p)
    dst=cache/f'{t}-{n}-{p.name}'
    if dst.exists():
        if dst.stat().st_size != n or digest(dst) != (expected or digest(p)):
            raise RuntimeError(dst)
        return dst
    if shutil.disk_usage(cache).free < n+30*1024**3:
        raise RuntimeError('Insufficient SSD space')
    tmp=dst.with_suffix('.partial'+str(os.getpid()))
    h=hashlib.sha256()
    with p.open('rb') as src, tmp.open('xb') as out:
        for b in iter(lambda: src.read(1024*1024), b''):
            h.update(b)
            out.write(b)
    if stamp(p)!=(n,t) or h.hexdigest()!=(expected or digest(tmp)):
        raise RuntimeError(p)
    tmp.rename(dst)
    return dst

def add(p,q):
    n,t=stamp(p)
    m,u=stamp(q)
    if n!=m or p.drive==q.drive: raise RuntimeError(p)
    print(p.name,'=>',q.name,n,flush=True)
    return f'{n}\t{t//100+116444736000000000}\t{u//100+116444736000000000}\t{p}\t{q}\n'

if sys.argv[2]=='hd':
    bank = {p.stat().st_size:p for d in [ssd/'Commun',ssd/'Langues'/'fr'] for p in d.glob('*.yh[dp]')}
    rows=[]
    for k,(n,t,sha,verified,*_) in json.loads((game/'Data/fr-textures.json').read_text('utf-8-sig')).items():
        p=game/'Assets'/k
        if not verified or stamp(p)!=(n,t): raise RuntimeError(p)
        q=bank.get(n)
        if not q or digest(q)!=sha: q=copy_checked(p,sha)
        rows.append(add(p,q))
    (base/'hd.tsv').write_text(''.join(rows),encoding='utf-8')
else:
    rows=[]
    for p in (game/'Data/mods').glob('*/romfs/*.fa'):
        start=stamp(p)
        q=copy_checked(p)
        if stamp(p)!=start: raise RuntimeError(p)
        rows.append(add(p,q))
    (base/'ReadCache.tsv').write_text((base/'hd.tsv').read_text(encoding='utf-8')+''.join(rows),encoding='utf-8')
