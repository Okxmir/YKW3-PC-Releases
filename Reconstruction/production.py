"""Assemble reconstruction tools alone, without profile, binary game, generated data or key."""
import argparse, io, json, os, subprocess, zipfile
from pathlib import Path
from dependencies import ROOT,WORK,CW,TOOLS_SHA,PORTS,verifier,sha
from deliver import ecrire

SRC=WORK/'sources/clockwork'
UPSTREAM='118cdcaee63d2f79b1ee36e2908eb8911e776f04'

def fichiers():
    outils=ROOT/'Reconstruction'
    yield from (CW/n for n in TOOLS_SHA)
    for sub,ext in [('',('.py','.ps1','.md','.txt','.html')),('src',('.cpp','.h','.cs')),('config',('.cs','.xaml','.txt')),('scenarios',('.cmdtxt','.json'))]:
        yield from (p for p in (outils/sub).glob('*') if p.is_file() and p.suffix in ext)
    if (SRC/'.git').is_dir():
        def git(*args):
            return subprocess.check_output(['git','-C',SRC,*args],text=True,encoding='utf8')
        if git('rev-parse','HEAD').strip()!=UPSTREAM:raise RuntimeError('Unexpected upstream version')
        tracked=git('ls-files','-co','--exclude-standard','-z').strip('\x00').split('\x00')
    else:
        tracked=[n.split('work/sources/clockwork/',1)[1] for n in json.loads(
            (ROOT/'FABRICATION.json').read_text('utf8'))['fichiers'] if n.startswith('work/sources/clockwork/')]
    for rel in tracked:
        path=SRC/rel
        if not path.resolve().is_relative_to(SRC.resolve()) or path.is_symlink(): raise ValueError(path)
        if path.suffix not in ('','.gitignore','.h','.cpp','.c','.md','.rs','.txt','.sh','.yml','.toml',
                               '.inc','.frag','.vert','.py','.lock','.manifest'):
            raise ValueError('Fichier non prévu '+rel)
        yield path

def assembler(dest):
    paths=sorted(set(fichiers()))
    for name,value in TOOLS_SHA.items():verifier(CW/name,value)
    data=io.BytesIO()
    names={}
    with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for path in paths:
            if not path.resolve().is_relative_to(ROOT.resolve()) or path.is_symlink(): raise ValueError(path)
            name=path.relative_to(ROOT).as_posix()
            names[name]=sha(path)
            z.write(path,name)
        evidence=dict(clockwork=UPSTREAM,vcpkg=PORTS,fichiers=names)
        z.writestr('FABRICATION.json',json.dumps(evidence,indent=2,ensure_ascii=False))
    with zipfile.ZipFile(data,'r') as z:
        if z.testzip() is not None: raise ValueError('CRC de la fabrication')
    ecrire(dest,data.getvalue())
    print(dest,len(paths),'sources et outils',dest.stat().st_size,'octets')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sortie',type=Path,default=ROOT/'YoKaiWatch3/Fabrication.zip')
    args=p.parse_args()
    if not args.sortie.resolve().is_relative_to(ROOT.resolve()) or args.sortie.suffix!='.zip':raise ValueError(args.sortie)
    assembler(args.sortie.resolve())
