"""Check the separation of HD frames without redoing inference."""
import json,re,hashlib
from pathlib import Path
from collections import Counter
from deliver import DIST,PROOF,digest,ecrire
from editions import SPLIT,CODES,index,commun
from check_locations import entries,body
from install_language import catalogue
from catalog import CAT
import textures as tx

def data(p,seen):
    h=hashlib.sha256()
    if p.suffix=='.yhd':
        with p.open('rb') as f:
            table=entries(f)
            f.seek(0)
            h.update(f.read(table[0][5]))
            for r in table:
                k=r[:4]
                if k in seen:raise ValueError((p,'double clé',k))
                buf=body(f,r)
                if len(buf)!=r[6]:raise ValueError((p,k))
                h.update(buf)
                seen[k]=(r[4],r[6],hashlib.sha256(buf).digest())
        rep=dict(entrees=len(table),sha256=h.hexdigest())
    else:rep=dict(sha256=digest(p))
    rep['octets']=p.stat().st_size
    return rep
def controler():
    proofs={}
    hd=DIST/'HD'
    shared=hd/'Commun'
    model=json.loads((PROOF/'controle-images.json').read_text('utf8'))['archives']
    cine=json.loads((PROOF/'controle-films.json').read_text('utf8'))['archives']
    variants=json.loads((PROOF/'etalonnage.json').read_text('utf8'))['films']
    name='yw3_evop_0103_en'
    files=set(model)|{p for p in cine if p!=name+'.yhv'}
    files.update(p[:-3]+'yht' for p in cine if p!=name+'.yhv')
    files.update(v['pack']['nom'] for n,v in variants.items() if v.get('pack') and n!=name)
    if {p.name for p in shared.iterdir()}!=files or len(files)!=32:raise ValueError('Uncle incomplete')
    original={}
    # A byte-for-byte reference for every compressed texture, including the individual levels.
    for n,r in sorted(model.items()):
        p=hd/n
        if p.stat().st_size!=r['bytes']:raise ValueError(p)
        print('Before separation',n,flush=True)
        data(p,original)
    relus={}
    for n in sorted(files):
        p=shared/n
        if not p.is_file() or p.is_symlink() or not re.fullmatch('[a-z0-9_]+[.]yh[dtv]|[a-z0-9_]+[.]yvc',n):
            raise ValueError(n)
        print('Socle',n,flush=True)
        details=data(p,relus)
        if p.suffix!='.yhd':
            q=hd/n
            if (not q.samefile(p) and digest(q)!=details['sha256']) or n in cine and cine[n]['bytes']!=details['octets']:
                raise ValueError(n)
        proofs[n]=details
    if relus.keys()!=commun() or len(relus)!=26122:raise ValueError('Shared identifiers')
    supplements={}
    for lg in CODES:
        rows={}
        from catalog import noms
        report=json.loads((PROOF/'retouches-eu.json').read_text('utf8'))[lg]
        for _,n,size,sha in catalogue(lg):
            p=SPLIT/'Langues'/lg/n
            if p.stat().st_size!=int(size):raise ValueError((lg,p))
            if n.endswith('.yhd'):
                d=data(p,rows)
                if d['sha256']!=sha:raise ValueError(p)
            if n.endswith('.yhp') and report['sha256']!=sha:raise ValueError(p)
        if rows.keys()&relus.keys() or rows.keys()|relus.keys()!=index(lg).keys():raise ValueError('Édition '+lg)
        if lg=='en' and {**relus,**rows}!=original:raise ValueError('Archival cutting')
        supplements[lg]=dict(textures=len(rows),total_textures=len(rows)+len(relus),
                             octets=sum(int(v[2]) for v in catalogue(lg)),fichiers=noms(lg))
    result=dict(communs=proofs,octets=sum(v['octets'] for v in proofs.values()),complements=supplements,
             catalogue_sha256=digest(CAT),textures=len(relus),entrees_recomposees=len(original),
             ecarts_trames_comprimees=0,edition_dans_la_base=False)
    ecrire(PROOF/'separation.json',json.dumps(result,ensure_ascii=False,indent=2))
    print(len(original),'textures recomposées sans différence,',len(proofs),'fichiers communs.',flush=True)
if __name__=='__main__':controler()
