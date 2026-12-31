"""Assemble the private folder. Do not collect ROM, profile, or extractions."""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, time, sys
import pefile
from collections import deque

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
BUILD=WORK/'build'
SOURCE=WORK/'sources'/'clockwork'
DIST=ROOT/'YoKaiWatch3'
PROOF=ROOT/'rapports'
NOW=str(time.time_ns())
WINDOWS=set('advapi32 bcrypt comdlg32 crypt32 dxgi gdi32 hid imm32 iphlpapi kernel32 mscoree msvcrt ntdll ole32 oleaut32 rpcrt4 secur32 setupapi shell32 shlwapi user32 userenv version winmm ws2_32 xmllite'.split())
PACKAGES='bzip2 curl libarchive libjpeg-turbo liblzma libspng lz4 sdl3 zlib zstd'.split()

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def copier(src,dst):
    if not dst.resolve().is_relative_to(ROOT):raise ValueError(dst)
    if dst.exists():
        if digest(dst)==digest(src):return
        bak=WORK/'originaux'/NOW/dst.relative_to(ROOT)
        bak.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(dst,bak)
    dst.parent.mkdir(parents=True,exist_ok=True)
    tmp=dst.with_suffix(dst.suffix+'.'+NOW+'.new')
    shutil.copy2(src,tmp)
    if digest(tmp)!=digest(src):raise OSError(src)
    tmp.replace(dst)

def ecrire(dst,data):
    if isinstance(data,str): data=data.encode('utf8')
    if dst.exists():
        if dst.read_bytes()==data:return
        bak=WORK/'originaux'/NOW/dst.relative_to(ROOT)
        bak.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(dst,bak)
    dst.parent.mkdir(parents=True,exist_ok=True)
    tmp=dst.with_suffix(dst.suffix+'.'+NOW+'.new')
    with tmp.open('xb') as f:f.write(data)
    tmp.replace(dst)

def runtime():
    vswhere=Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
    v=Path(subprocess.check_output([vswhere,'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath','-utf8'],encoding='utf8').strip())
    opts=sorted((v/'VC/Redist/MSVC').glob('*/x64/Microsoft.VC*.CRT'))
    if not opts: raise FileNotFoundError("Redistribuable C++ x64 de Visual Studio")
    return opts[-1]

def details(p):
    pe=pefile.PE(str(p),fast_load=True)
    try:
        if pe.FILE_HEADER.Machine!=0x8664 or pe.OPTIONAL_HEADER.Magic!=0x20b:raise RuntimeError('Pas x64 '+str(p))
        pe.parse_data_directories(directories=[1,13,14])
        names={d.dll.decode('ascii').lower() for k in ('DIRECTORY_ENTRY_IMPORT','DIRECTORY_ENTRY_DELAY_IMPORT') for d in getattr(pe,k,[])}
        return dict(x64=True,gui=pe.OPTIONAL_HEADER.Subsystem==2,importe=sorted(names),sha256=digest(p),taille=p.stat().st_size)
    finally: pe.close()

def assembler(jeu_seul=False):
    redistribuable=runtime()
    files={p.name.lower():p for folder in (redistribuable,BUILD) for p in folder.iterdir()
           if p.suffix.lower() in ('.exe','.dll') and p.is_file()}
    queue=deque(['yokaiwatch3.exe'] if jeu_seul else ['yokaiwatch3.exe','configurer.exe'])
    deps={}
    while queue:
        key=queue.popleft()
        if key in deps:continue
        if key not in files:raise FileNotFoundError(key)
        p=files[key]
        deps[key]=info=details(p)
        if key.endswith('.exe') and not info['gui']:raise ValueError(key)
        for dep in info['importe']:
            if not dep.startswith(('api-ms-','ext-ms-')) and Path(dep).stem not in WINDOWS:
                queue.append(dep)
    decl=set(re.findall(r'^void (f_[0-9a-f]{8})\(',(WORK/'genere/funcs.h').read_text('ascii'),re.M))
    link=(BUILD/'YoKaiWatch3.map').read_text('latin1')
    refs=set(re.findall(r'\b(f_[0-9a-f]{8})\s+[0-9a-f]+ f [^\n]*?recomp_',link,re.I))
    if len(decl)!=38741 or refs!=decl:raise RuntimeError(f'Génération {len(decl)}, édition de liens {len(refs)}, manquantes {len(decl-refs)}')
    for key in deps:
        p=files[key]
        copier(p,DIST/p.name)
    proofs=dict(code='00040000001d6800',fonctions_C=len(decl),fonctions_liees=len(refs),
                manquantes=sorted(decl-refs),sources=len(list((WORK/'genere').glob('recomp_*.c'))),
                lien_sha256=digest(BUILD/'YoKaiWatch3.map'),build=deps)
    regional=BUILD/'versions/liaison-langues.json'
    if regional.is_file():
        proofs['editions']=json.loads(regional.read_text('utf8'))
        if proofs['editions']['total']!=len(decl):raise ValueError('Number of functions per edition')
    ecrire(PROOF/'liaison.json',json.dumps(proofs,ensure_ascii=False,indent=2))
    licenses=DIST/'Licences'
    copier(SOURCE/'LICENSE',licenses/'Clockwork.txt')
    copier(SOURCE/'runtime/third_party/imgui/LICENSE.txt',licenses/'Dear-ImGui.txt')
    vcpkg=Path(os.environ.get('YKW3_VCPKG',WORK/'outils/vcpkg'))/'installed'
    for k in PACKAGES:
        copier(vcpkg/'x64-windows/share'/k/'copyright',licenses/(k+'.txt'))
    version=sorted(p.stem.replace('_x64-windows','') for p in (vcpkg/'vcpkg/info').glob('*.list') if p.name.split('_')[0] in PACKAGES)
    if len(version)!=len(PACKAGES):raise RuntimeError('Inventory of incomplete licenses')
    ecrire(licenses/'Composants.txt',"""Local application for personal copies of Yo-kai Watch 3 Europe. ALZP, ALZF, ALZD, ALZI and ALZS editions according to the sources provided. The graphics and sound elements of the game belong to their holders. Keep this folder, the compiled program and packages on its own hardware. Clockwork, watchmakerers https://github.com/watchmakerers/clockwork Working version 118cdcaee63d2f79b1ee36e2908eb8911e776e04 with local adaptations. Dear ImGui provided in Clockwork sources. MSVC x64 components provided by Microsoft Visual Studio Redist folder. PC interface in C# and WPF, Microsoft .NET Framework 4.8. Offline processing of images with Real-ESRGAN AnimeVideo v3 by Xintao Wang https://github.com/xinntao/Real-ESRGAN https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan The game uses already calculated images. It does not load any models in the game. Manufacturing tools separated from the application, including PyTorch CUDA and FFmpeg. Windows binary libraries, vcpkg versions"""+'\n'.join(version)+'\n')
    print('Functions generated and linked',len(refs),'| binaires déployés et contrôlés',len(deps),flush=True)
    print(' '.join(files[k].name for k in deps))
    return [DIST/files[k].name for k in deps]

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jeu-seul',action='store_true',help='Omettre le panneau WPF')
    assembler(p.parse_args().jeu_seul)
