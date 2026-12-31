"""Verification and integration of images specific to decoding each official opening."""
from editions import *
from localized_movies import titre
from test_folders import emplacement
from game_movies import LOGO
import check_movies as lecture
import calibration as et
from deliver import SOURCE, ecrire, PROOF
import sys, argparse
from split import reutiliser

def plan(lg,trial,net):
    n=titre(lg)
    essai=emplacement(trial)
    log=(essai/'jeu.log').read_text('utf8',errors='replace')
    if 'edition: '+lg+' '+ED[lg][0] not in log:raise ValueError(trial)
    ref=json.loads((WORK/'analyses/mobiclip.json').read_text())
    del ref[titre('en')]
    lecture.ANALYSIS=WORK/'analyses'
    tables={name:lecture.keys(name,info['height'])for name,info in ref.items()}
    d=carte(lg)
    lecture.ANALYSIS=d/'analyses'
    et.EXTRACT=d/'extrait/romfs'
    info=json.loads((d/'analyses/mobiclip.json').read_text())
    ref.update(info)
    tables[n]=lecture.keys(n,info[n]['height'])
    allowed={t for seq in tables.values() for row in seq for t in row}
    name,changes,report,source=et.analyser(trial,ref,tables,allowed)
    if name!=n or not source or not changes:raise ValueError((lg,name))
    pairs={}
    for s,target in changes:
        if s in allowed or target not in allowed or pairs.setdefault(s,target)!=target:
            raise ValueError('Conflit de signature')
    items=[[*k,*v] for k,v in sorted(pairs.items())]
    if net is not None:
        from variants import produire
        dst=d/'textures'
        v=produire(n,source,net,dst)
        report['pack']=v
        reutiliser(dst/v['nom'],SPLIT/'Langues'/lg/v['nom'])
        ecrire(d/'analyses/positions.json',json.dumps(items))
        ecrire(d/'analyses/variantes.json',json.dumps(report,indent=2,ensure_ascii=False))
    return report,items

def assembler():
    from deliver import digest
    out=['// Generated from complete playbacks of the local versions. Each row is scoped to one edition.']
    details={}
    def triple(parts):return '{'+','.join(f'0x{x:016x}ULL' for x in parts)+'}'
    base={}
    for s in (SOURCE/'runtime/src/video/film_matches.inc').read_text('ascii').splitlines():
        p=tuple(int(x,16) for x in re.findall('0x([0-9a-f]{16})ULL',s))
        if p:base[p[:3]]=p[3:]
    if len(base)!=595:raise ValueError('Reference video dictionary')
    for num,lg in enumerate(CODES[1:],1):
        a=carte(lg)/'analyses'
        report=json.loads((a/'variantes.json').read_text('utf8'))
        rows=json.loads((a/'positions.json').read_text())
        pack=report['pack']
        if len(rows)!=pack['images'] or digest(SPLIT/'Langues'/lg/pack['nom'])!=pack['sha256']:
            raise ValueError('Validation vidéo '+lg)
        for row in rows:
            loc=tuple(row[:3])
            if loc in base and tuple(row[3:])!=base[loc]:raise ValueError('Conflict with common images')
            out.append('{%d,%s,%s},'%(num,triple(row[:3]),triple(row[3:])))
        details[lg]=report
    ecrire(SOURCE/'runtime/src/video/film_langues.inc','\n'.join(out)+'\n')
    ecrire(PROOF/'ouvertures.json',json.dumps(details,indent=2,ensure_ascii=False))
    print(len(out)-1,'associations pour les quatre autres éditions')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--integrer',action='store_true')
    p.add_argument('--assembler',action='store_true')
    p.add_argument('langue_essai',nargs='*')
    args=p.parse_args()
    net=None
    if args.integrer:
        from ai import Anime
        net=Anime()
    for name in args.langue_essai:
        lg,trial=name.split('=')
        if lg not in CODES[1:]:raise ValueError(lg)
        plan(lg,trial,net)
    if args.assembler:assembler()
