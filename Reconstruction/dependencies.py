"""External manufacturing dependencies, separated from game files."""
from pathlib import Path
import hashlib, os, shutil, subprocess, sys, urllib.request, zipfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'work'
TOOLS = WORK / 'outils'
CW = TOOLS / 'cw/clockwork-windows-x86_64/tools'
PORTS = '41536654189961b6bf8ff603207f7efc2cf98ca3'
ESRGAN = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip'
ZIPSHA = 'abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d'
TOOLS_SHA = {
    'ctrx.exe':'23ab3ea2800f1a524b2bddcf7b53135069daee1f597333dfe341ff1b5f45ddc9',
    'recomp.exe':'7e5a5ac4185068d309856ebddd70b72948f67d2d1f157f690fdFA22dad9ff83c'.lower()
}
PACKAGES = ('sdl3[vulkan]', 'libarchive', 'curl[sspi,ssl]', 'zstd', 'libjpeg-turbo[turbojpeg]', 'libspng', 'zlib')

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def verifier(path, expected):
    got = sha(path)
    if got != expected.lower():
        raise ValueError(f'Intégrité de {path.name}  {got} ≠ {expected}')

def run(*cmd, cwd=ROOT, env=None):
    print('\n>',subprocess.list2cmdline([str(i) for i in cmd]),flush=True)
    subprocess.run(cmd, check=True, cwd=cwd, env=env)

def natif(local, jobs):
    if local:
        vp = local.resolve()
    else:
        vp = TOOLS / 'vcpkg'
        env = dict(os.environ, VCPKG_DISABLE_METRICS='1', VCPKG_MAX_CONCURRENCY=str(jobs))
        cache = TOOLS / 'bin-cache'
        cache.mkdir(exist_ok=True, parents=True)
        env['VCPKG_BINARY_SOURCES'] = f'clear;files,{cache},readwrite'
        if not vp.exists():
            run('git','init','-q',vp)
            run('git','fetch','--depth=1','https://github.com/microsoft/vcpkg.git',PORTS,cwd=vp)
            run('git','switch','--detach','FETCH_HEAD',cwd=vp)
        if subprocess.check_output(['git','rev-parse','HEAD'],cwd=vp,text=True).strip()!=PORTS:
            raise ValueError('The local version of the ports has changed. Enter --vcpkg to reuse a facility.')
        if not (vp/'vcpkg.exe').is_file():
            run(vp/'bootstrap-vcpkg.bat','-disableMetrics',cwd=vp,env=env)
        run(vp/'vcpkg.exe','install',*(p+':x64-windows' for p in PACKAGES),cwd=vp,env=env)
    for check in ('scripts/buildsystems/vcpkg.cmake','installed/x64-windows/include/SDL3/SDL.h',
                  'installed/x64-windows/include/turbojpeg.h','installed/x64-windows/include/spng.h'):
        if not (vp/check).is_file():
            raise FileNotFoundError(vp/check)
    os.environ['YKW3_VCPKG'] = str(vp)

def ncnn(archive):
    src = archive or TOOLS/'esrgan.zip'
    if not src.is_file() and not archive:
        tmp=src.with_suffix('.download')
        with urllib.request.urlopen(ESRGAN,timeout=120) as h,tmp.open('xb') as f:
            shutil.copyfileobj(h,f)
        verifier(tmp,ZIPSHA)
        tmp.rename(src)
    verifier(src,ZIPSHA)
    base=TOOLS/'esrgan'
    files=['realesrgan-ncnn-vulkan.exe','vcomp140.dll']
    files+=['models/realesr-animevideov3-x4.'+ext for ext in ('bin','param')]
    with zipfile.ZipFile(src) as z:
        for name in files:
            data=z.read(name)
            out=base/name
            out.parent.mkdir(exist_ok=True,parents=True)
            if out.exists():
                if out.read_bytes()!=data: raise FileExistsError(out)
            else:
                with out.open('xb') as f:f.write(data)
    verifier(base/files[2],'548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d')

def cuda():
    dest=TOOLS/'ia'
    py=dest/'Scripts/python.exe'
    if not py.is_file():
        run(sys.executable,'-m','venv','--system-site-packages',dest)
    # The caller can itself be running in a venv. In that case the child
    # environment does not necessarily see the caller's installed packages.
    run(py,'-m','pip','install','--no-cache-dir','-r',ROOT/'Reconstruction/requirements.txt')
    run(py,'-m','pip','install','--no-cache-dir','torch==2.11.0+cu128',
        '--index-url','https://download.pytorch.org/whl/cu128')
    run(py,'-c','import torch; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0))')
    return py
