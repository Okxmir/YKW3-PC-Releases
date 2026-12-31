"""Common files and five separate complements. Copy Zstd frames without loss."""
from editions import *
from check_locations import entries,body
from deliver import digest,ecrire
import shutil

def reutiliser(src,dst):
    if dst.exists():
        if not src.samefile(dst) and digest(src)!=digest(dst):
            raise FileExistsError(dst)
        return
    dst.parent.mkdir(exist_ok=True,parents=True)
    try:os.link(src,dst)
    except OSError:
        partial=dst.with_suffix(dst.suffix+'.%d.tmp'%os.getpid())
        shutil.copyfile(src,partial)
        if digest(src)!=digest(partial):raise OSError(str(dst))
        partial.rename(dst)

def nouveau(dest,rows):
    if not rows:raise ValueError('Lot vide '+dest.name)
    if dest.exists():
        with dest.open('rb') as f:present=entries(f)
        if [r[:5]+r[6:] for p,r in rows]!=[r[:5]+r[6:] for r in present]:
            raise FileExistsError(dest)
        return
    if len(set(p for p,r in rows))==1:
        with rows[0][0].open('rb') as f:
            if [r for p,r in rows]==entries(f):
                reutiliser(rows[0][0],dest)
                return
    partial=dest.with_suffix(dest.suffix+'.%d.part'%os.getpid())
    table=[]
    readers={}
    try:
        with partial.open('xb') as f:
            f.write(tx.HEADER.pack(tx.MAGIC,len(rows),tx.ENTRY.size))
            f.write(bytes(len(rows)*tx.ENTRY.size))
            for path,r in rows:
                if path not in readers:readers[path]=path.open('rb')
                data=body(readers[path],r)
                if len(data)!=r[6]:raise IOError(path)
                table.append(tx.ENTRY.pack(*r[:5],f.tell(),*r[6:]))
                f.write(data)
            f.seek(tx.HEADER.size)
            f.write(b''.join(table))
            f.flush();os.fsync(f.fileno())
    finally:
        for reader in readers.values():reader.close()
    with partial.open('rb') as f:
        if len(entries(f))!=len(rows):raise ValueError(dest)
    partial.rename(dest)

def separer(source=tx.PACK,dest=SPLIT):
    common=dest/'Commun'
    common.mkdir(exist_ok=True,parents=True)
    keys=commun()
    totals=set()
    en=[]
    arrived=set()
    for cat in tx.ORDER:
        path=source/(cat+'.yhd')
        core=[]
        with path.open('rb') as f:
            for r in entries(f):
                if r[:4] in arrived:raise ValueError('Doublon')
                arrived.add(r[:4])
                if r[:4] in keys:
                    core.append((path,r))
                    totals.add(r[:4])
                else:en.append((path,r))
        nouveau(common/path.name,core)
        print(cat,len(core),flush=True)
    if totals!=keys or arrived!=set(index('en')):raise ValueError('Couverture anglaise')
    for p in source.iterdir():
        if p.suffix in ('.yhv','.yht','.yvc') and not p.stem.endswith('_en'):
            reutiliser(p,common/p.name)
    if len(list(common.glob('*.yhv')))!=7:raise ValueError('Films communs')
    for lg in CODES:
        target=dest/'Langues'/lg
        target.mkdir(exist_ok=True,parents=True)
        plan=target/'Traduction.yhd'
        if lg=='en':
            nouveau(plan,en)
            base=source
            # A second production always starts from the basic English lines.
            # Replace only a revision from the same workshop, after archiving.
            initial=source/'Enseignes.yhp'
            prev=target/initial.name
            if prev.exists() and digest(initial)!=digest(prev):
                from deliver import copier,PROOF
                current=json.loads((PROOF/'retouches-eu.json').read_text('utf8'))['en']
                if current['sha256']!=digest(prev) or 'instruments' not in current:raise FileExistsError(prev)
                copier(initial,prev)
            else:reutiliser(initial,prev)
        else:
            base=carte(lg)/'textures'
            reutiliser(base/'Traduction.yhd',plan)
        for f in base.glob('yw3_evop_0103_'+lg+'.*'):
            if f.suffix in ('.yhv','.yht','.yvc'):reutiliser(f,target/f.name)
        with plan.open('rb') as f:lst=entries(f)
        a={r[:4] for r in lst}
        if len(a)!=len(lst) or a&keys or a|keys!=set(index(lg)):
            raise ValueError('Couverture '+lg)
        print(lg,len(keys),len(a),plan.stat().st_size,flush=True)

if __name__=='__main__':separer()
