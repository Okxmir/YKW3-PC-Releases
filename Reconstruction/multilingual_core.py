"""Collects the C outputs of Clockwork without rewriting translations or generated files. Each call table and shared function is checked byte byte. Variations are placed in three independent compilation units, then distributed to execution according to the ID of the loaded cartridge."""
from pathlib import Path
import re, json, hashlib, argparse
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
CODES=('en','fr','de','it','es')
FONCTIONS={'recomp_0010.c':'f_0010c5f4','recomp_0012.c':'f_00125c58','recomp_0052.c':'f_005273e4'}
DEBUT=re.compile(rb'(?m)^void (f_[0-9a-f]{8})\(Ctx \*RECOMP_RESTRICT ctx\) \{')

def ecrire(path,raw):
    if path.exists():
        if path.read_bytes()==raw: return
        from deliver import ecrire as garder
        garder(path,raw)
    else:
        with path.open('xb') as f:f.write(raw)

def paysage(b,name):
    starts=list(DEBUT.finditer(b))
    i,=[j for j,s in enumerate(starts) if s[1].decode()==name]
    pos=starts[i].start()
    end=starts[i+1].start() if i+1<len(starts) else len(b)
    prefix,fun,after=b[:pos],b[pos:end],b[end:]
    if not fun.rstrip().endswith(b'}'): raise ValueError(name)
    return prefix,fun,after

def construire():
    dirs={'en':WORK/'genere'}
    for lg in CODES[1:]:
        d=WORK/'langues'/lg/'genere'
        if d.is_dir():dirs[lg]=d
    dest=WORK/'build'/'versions'
    dest.mkdir(exist_ok=True,parents=True)
    ref=dirs['en']
    units={p.name for p in ref.glob('*.c')}|{'funcs.h'}
    if not set(FONCTIONS)<=units or 'lookup.c' not in units:raise ValueError('Incomplete ALZP emission')
    for lang,d in dirs.items():
        if {p.name for p in d.glob('*.c')}|{'funcs.h'}!=units:raise ValueError('Liste des unités différente '+lang)
    count=0
    results={'langues':list(dirs),'fonctions':{},'unites':len(units)-2}
    for unit in sorted(units):
        a=(ref/unit).read_bytes()
        if unit.startswith('recomp_'):count+=len(DEBUT.findall(a))
        if unit not in FONCTIONS:
            for code,d in list(dirs.items())[1:]:
                if (d/unit).read_bytes()!=a:raise ValueError('Autre unité différente '+unit+' '+code)
            continue
        name=FONCTIONS[unit]
        prefix,fun,after=paysage(a,name)
        blocks=[]
        arms=[]
        details={}
        for code,d in dirs.items():
            first,body,last=paysage((d/unit).read_bytes(),name)
            if first!=prefix or last!=after:raise ValueError('Autre écart '+unit)
            # Local implementations keep the original guest entry, registers,
            # branches, offsets, literal pool and calls, including recursion.
            variant=name+'_'+code
            implementation=body.replace(('void '+name+'(').encode(),('static void '+variant+'(').encode(),1)
            blocks.append(implementation)
            arms.append('    case %d: %s(ctx); return;'%(CODES.index(code),variant))
            details[code]=hashlib.sha256(body).hexdigest()
        results['fonctions'][name]=details
        tail=('void '+name+'(Ctx *RECOMP_RESTRICT ctx) {\n'
              '    switch (ykw3_edition_index()) {\n'+'\n'.join(arms)+'\n'
              '    default: '+name+'_en(ctx); return;\n    }\n}\n\n')
        data=prefix+b'extern unsigned ykw3_edition_index(void);\n'+b'\n'.join(blocks)+tail.encode()+after
        ecrire(dest/unit,data)
    if count!=38741:raise ValueError('Décompte C '+str(count))
    results['total']=count
    results['communes']=count-len(FONCTIONS)
    flags=sum(1<<CODES.index(lg) for lg in dirs)
    ecrire(dest/'mask.txt',str(flags).encode('ascii'))
    ecrire(dest/'liaison-langues.json',(json.dumps(results,indent=2)+'\n').encode())
    print('Related editions',','.join(dirs),'| fonctions communes',results['communes'],'| variantes',len(FONCTIONS))

if __name__=='__main__':construire()
