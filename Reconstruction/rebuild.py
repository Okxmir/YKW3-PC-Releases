"""Native reconstruction from the manufacturing depot and European personal cartridges."""
from cartridges import reperer,CODES,SOMMES,carte,SPLIT
import argparse, importlib, json, os, platform, shutil, subprocess, sys, time
from pathlib import Path
from dependencies import ROOT, WORK, CW, TOOLS, TOOLS_SHA, verifier, run, natif, ncnn, cuda

ROM = 'a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994'
SRC = ROOT / 'Reconstruction'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rom',type=Path,help='Chemin de la copie fournie, ouverte en lecture seule')
    p.add_argument('--editions',type=Path,help='Dossier des cinq éditions personnelles pour le binaire multilingue et les packs séparés')
    p.add_argument('--complet',action='store_true',help='Recalculer les packs HD, les films et le panneau de configuration')
    p.add_argument('--vcpkg',type=Path,help='Arbre vcpkg déjà prêt en x64-windows')
    p.add_argument('--esrgan',type=Path,help='Zip officiel de Real-ESRGAN NCNN déjà disponible')
    p.add_argument('--python-cuda',type=Path,help='Python existant avec les modules de requirements.txt et PyTorch CUDA')
    p.add_argument('--taches',type=int,default=7,choices=range(1,25))
    p.add_argument('--verifier',action='store_true',help='Examiner uniquement les entrées, sans installation ni compilation')
    a=p.parse_args()
    start=time.monotonic()
    for arg in ('rom','vcpkg','esrgan','python_cuda','editions'):
        path=getattr(a,arg)
        if path is not None:setattr(a,arg,path.resolve(strict=True))
    os.chdir(ROOT)
    if os.name!='nt' or sys.maxsize<2**32 or sys.version_info<(3,11):
        raise SystemExit('Utiliser Python x64 3.11 ou plus sur Windows x64.')
    for mod in ('numpy','PIL','pefile','psutil','zstandard'):
        importlib.import_module(mod)
    rom=a.rom.resolve(strict=True)
    if not rom.is_file() or rom.stat().st_size!=2**32:
        raise ValueError('Expected file of 4 Gio for the European version ALZP.')
    verifier(rom,ROM)
    versions={'en':rom}
    if a.editions:
        versions=reperer(a.editions)
        if set(versions)!=set(CODES) or not versions['en'].samefile(rom):raise ValueError('The five separate editions, including the ALZP cartridge indicated, are required here.')
        for code in CODES[1:]:verifier(versions[code],SOMMES[code])
    if a.verifier and (ROOT/'FABRICATION.json').is_file():
        mapping=json.loads((ROOT/'FABRICATION.json').read_text('utf8'))['fichiers']
        if not mapping: raise ValueError('Empty manufacturing inventory')
        for part,expected in mapping.items():
            src=(ROOT/part).resolve(strict=True)
            if not src.is_relative_to(ROOT):raise ValueError(part)
            verifier(src,expected)
        print(len(mapping),'fichiers de fabrication conformes à leur inventaire.',flush=True)
    for name,value in TOOLS_SHA.items(): verifier(CW/name,value)
    for name in ('CMakeLists.txt','runtime/src/frontend/fusion.cpp','runtime/src/video/remaster.cpp'):
        if not (WORK/'sources/clockwork'/name).is_file():raise FileNotFoundError(name)
    if a.complet:
        for exe in ('ffmpeg','ffprobe'):
            if not shutil.which(exe):raise FileNotFoundError(exe)
    ps=shutil.which('pwsh') or shutil.which('powershell')
    if not ps:raise FileNotFoundError('PowerShell')
    print('Compliant inputs, ALZP cartridge and verified Clockwork tools.',flush=True)
    if a.verifier:return
    # A building never contains data or parts of another file.
    for target in [ROOT/'YoKaiWatch3',WORK/'genere',WORK/'extrait',WORK/'build',WORK/'analyses',WORK/'tuiles.bin',WORK/'langues']:
        if target.exists(): raise FileExistsError(f'Utiliser un dossier de fabrication vierge. Chemin existant  {target}')
    if shutil.disk_usage(ROOT).free<((128 if a.editions else 76) if a.complet else (4 if a.vcpkg else 18))*2**30:
        raise OSError('Insufficient free space for intermediate files and compilation.')
    os.environ.update(VCPKG_DISABLE_METRICS='1', YKW3_PYTHON=sys.executable, PYTHONUTF8='1')
    def script(name,*args,py=sys.executable):
        run(py,'-X','utf8','-u',SRC/(name+'.py'),*args)
    def powershell(file,*args):
        run(ps,'-NoProfile','-NonInteractive','-File',SRC/(file+'.ps1'),*args)
    natif(a.vcpkg,a.taches)
    if a.complet or a.esrgan:ncnn(a.esrgan)
    if a.complet:
        accel = a.python_cuda.resolve(strict=True) if a.python_cuda else cuda()
        run(accel,'-c','import torch,numpy,PIL,zstandard,psutil,pefile; assert torch.cuda.is_available()')
    work=WORK/'extrait'
    run(CW/'ctrx.exe',*(() if a.complet else ('--code-only',)),rom,work)
    run(CW/'recomp.exe','emit',work,WORK/'genere')
    for code,source in versions.items():
        if code=='en':continue
        d=carte(code)
        d.mkdir(exist_ok=False,parents=True)
        (d/'original.txt').write_text(SOMMES[code]+'\n',encoding='ascii')
        run(CW/'ctrx.exe',*(() if a.complet else ('--code-only',)),source,d/'extrait')
        run(CW/'recomp.exe','emit',d/'extrait',d/'genere')
    powershell('compilation','-Cible','images')
    if a.complet or a.esrgan:script('icone')
    powershell('compilation','-Cible','jeu','-Taches',str(a.taches))
    if a.complet:
        for step in ('inventaire','extraire','empreintes','films'): script(step)
        stats=json.loads((WORK/'analyses/extraction.json').read_text('utf8'))
        if stats['errors'] or stats['distinct']!=28334 or stats['base']!=44477:
            raise RuntimeError('The image count differs from the initial control.')
        stats_video=json.loads((WORK/'analyses/mobiclip.json').read_text('utf8'))
        if len(stats_video)!=8 or sum(r['frames'] for r in stats_video.values())!=38389:
            raise RuntimeError('The count of video images differs from the initial control.')
        for step in ('textures','cinematiques'): script(step,py=accel)
        script('chronologie')
        script('verifier','--integral')
        script('controle_lieux')
        script('enseignes')
        # The five sets of near-matching surfaces have their own native
        # decoder pass. No captures or user profiles ship in the sources.
        script('collecte_video',rom,'--integrer',py=accel)
        powershell('compilation','-Cible','jeu','-Taches',str(a.taches))
        powershell('compilation','-Cible','films','-Taches',str(a.taches))
        script('controle_variantes','lectureSupplement','--calibrer','temoins1')
        script('illustrations')
        (WORK/'originaux').mkdir(exist_ok=True,parents=True)
        if a.editions:
            script('editions','inventaire')
            script('editions','index')
            script('editions','textures',py=accel)
            script('films_localises','--index','--images',py=accel)
            script('controle_editions','--editions',a.editions)
            script('separer')
            script('roles_langues')
            script('retouches_eu','--taches',str(min(a.taches,4)))
            script('integrer_instruments','--publier','--taches',str(min(a.taches,4)))
            powershell('compilation','-Cible','jeu','-Taches',str(a.taches))
            movies=[]
            for code in CODES[1:]:
                essai='generique_'+code
                movies.append(code+'='+essai)
                script('essai',essai,'--exe',WORK/'build'/'YoKaiWatch3.exe','--rom',versions[code],
                       '--packs',SPLIT,'--large','--unique','--sans-son','--temoins-video',
                       '--langue',str(CODES.index(code)+1),'--film-controle','yw3_evop_0103_'+code,
                       '--commandes','wait 7400;until titre 2440;wait 125;quit','--duree','500')
            script('ouvertures','--integrer','--assembler',*movies,py=accel)
            powershell('compilation','-Cible','jeu','-Taches',str(a.taches))
            script('catalogue','--depot',ROOT/'Packs')
            script('installation_langue')
        powershell('configurer')
        script('livrer')
    else:
        script('livrer','--jeu-seul')
    verifier(rom,ROM)
    for code in CODES[1:]:
        if code in versions:verifier(versions[code],SOMMES[code])
    linkage=json.loads((ROOT/'rapports/liaison.json').read_text('utf8'))
    if set(linkage['editions']['langues'])!=set(versions):raise ValueError('Check Edit Mask')
    print('Reconstruction completed',linkage['fonctions_liees'],'fonctions liées en',round(time.monotonic()-start,1),'s.',flush=True)
    print(ROOT/'YoKaiWatch3'/'YoKaiWatch3.exe')
    print('Place the YoKaiWatch3 folder next to the cartridge. The cartridge remains indispensable.')
if __name__=='__main__':main()
