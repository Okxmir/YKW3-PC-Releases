"""Associate resources by path in the archive for layer placement. Role IDs do not apply to texture decoding, audio, or replacements. They are used to interpret the layout of drawings."""
from editions import *
from collections import defaultdict

def canon(p,lang):
    return re.sub(r'([/_])'+lang+r'(?=[_/\.])',r'\1$$',p)

def liens(lg):
    db={extraire.key_name(brut(r)):r for r in index(lg).values()}
    with (carte(lg)/'analyses/liens.tsv').open('r',encoding='utf8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            yield r['archive'],r['name'],int(r['level']),db[r['key']]

def couples(lg,anglais=None):
    if anglais is None:
        anglais={(canon(n,'en'),level):r for a,n,level,r in liens('en') if a=='yw_lg_en.fa'}
    for arc,name,lvl,row in liens(lg):
        if arc=='yw_a.fa':continue
        ref=anglais.get((canon(name,lg),lvl))
        if ref is not None:yield name,row,ref

def references():
    src=WORK/'sources/clockwork/runtime/src'
    data=set()
    for nom in ['frontend/fusion.cpp','frontend/sdl.cpp','video/gpu/gpu.cpp','video/composition.h',
                'video/composition.cpp','video/gpu/map_layout.inc','video/map_atlas.h','video/gpu/legends.inc']:
        data.update(x.lower() for x in re.findall(r'0x([0-9A-Fa-f]{16})',(src/nom).read_text(encoding='utf8')))
    return data

def plan(lg,ref=None):
    ref=references() if ref is None else ref
    out=defaultdict(set)
    samples={}
    raws={r['gpu'] for r in index(lg).values()}
    for n,r,e in couples(lg):
        if e['gpu'] in ref:
            if r['gpu']!=e['gpu'] and r['gpu'] not in ref:
                out[r['gpu']].add(e['gpu'])
                samples[r['gpu']]=n
    conflicts={k:sorted(v) for k,v in out.items() if len(v)>1}
    aliases={k:next(iter(v)) for k,v in out.items() if len(v)==1}
    assoc={k:v for k,v in aliases.items() if v not in raws}
    missing=(ref&{r['gpu'] for r in index('en').values()})-(set(aliases.values())|raws)
    return aliases,conflicts,sorted(missing),samples

def cartographie():
    src=WORK/'sources/clockwork/runtime/src'
    groups=defaultdict(set)
    for line in (src/'video/map_atlas.h').read_text(encoding='utf8').splitlines():
        if line.startswith('inline bool '):klass=line[12:].split('(')[0]
        for k in re.findall(r'0x([0-9a-f]{16})ULL',line):groups[k].add(klass)
    out=['// Generated from the paths of the five supplied cartridges. Only affects layout.',
        '#pragma once','#include "edition.h"','#include <algorithm>',
        'namespace edition {','inline uint64_t role(uint64_t texture) {',
        '    if (!selected || !texture) return texture;',
        '    struct Pair { uint64_t physical, logical; };',
        '    const Pair *first=nullptr, *end=nullptr;','    switch(selected) {']
    ref=references()
    for i,lg in enumerate(CODES[1:],1):
        a,b,m,names=plan(lg,ref)
        covered=set()
        for k,options in b.items():
            classes={tuple(sorted(groups[r])) for r in options}
            if len(classes)!=1 or not classes.issubset({('world_labels',),('local_labels',),('tutorials',)}):
                raise ValueError((lg,k,options,classes))
            a[k]=options[0]
            covered.update(options)
        if set(m)-covered:
            # One map label exists in two English variants. The DE and IT
            # editions use the same physical cell for both areas.
            for path,r,e in couples(lg):
                if e['gpu'] in m and groups[e['gpu']]==groups[r['gpu']]=={'world_labels'}:
                    covered.add(e['gpu'])
        if set(m)-covered:raise ValueError((lg,set(m)-covered))
        out+=['    case %d: { // %s'%(i,lg),'        static constexpr Pair rows[]={']
        out.extend('            {0x%sULL,0x%sULL},'%(k,v) for k,v in sorted(a.items()))
        out+=['        };','        first=rows; end=rows+sizeof(rows)/sizeof(Pair); break;', '    }']
        print(lg,len(a),'rôles de disposition, dont',len(b),'atlas ayant plusieurs chemins de la même famille.')
    out+=['    default:return texture;','    }',
          '    auto p=std::lower_bound(first,end,texture,[](const Pair& a,uint64_t v){return a.physical<v;});',
          '    return p!=end && p->physical==texture ? p->logical : texture;','}','} // namespace edition','']
    from deliver import ecrire
    ecrire(src/'video/language_roles.h','\n'.join(out))

if __name__=='__main__':cartographie()
