"""Install verified, local dependencies without pip, admin rights or a global Python."""
import ctypes, hashlib, json, os, shutil, sys, time, urllib.request, zipfile
import re, ssl, subprocess
from urllib.parse import urlsplit
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
RUNTIME=ROOT/'Runtime'
CACHE=RUNTIME/'Downloads'
DEPS=json.loads((BASE/'downloads.json').read_text('utf8'))
def status(percent,msg):
    print(f'@{percent} {msg}',flush=True)
def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urlsplit(newurl).scheme!='https':raise ValueError('Unsafe download redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def sources(key,url):
    yield url
    if key=='model':
        # Official release asset for realesrgan-ncnn-vulkan-20220424-windows.zip.
        yield 'https://api.github.com/repos/xinntao/Real-ESRGAN/releases/assets/63494469'
    elif key in ('torch_cpu','torch_cu128') and url.startswith('https://download-r2.pytorch.org/'):
        yield url.replace('://download-r2.', '://download.',1)

def windows_download(key,url,part,length,transfers):
    # Windows curl uses Schannel's certificate chain builder. Never accept
    # invalid certificates, read a user curlrc, or follow HTTP redirects.
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe'
    for source in sources(key,url):
        host=urlsplit(source).hostname
        offset=part.stat().st_size if part.exists() else 0
        if offset==length and digest(part)==DEPS[key][1]:return
        status(28,f'Retrying {key} via Windows HTTPS  /  {host}')
        cmd=[str(curl),'--disable','--proto','=https','--proto-redir','=https',
             '--location','--max-redirs','8','--silent','--fail','--connect-timeout','30',
             '--speed-limit','1','--speed-time','120','--user-agent','PC-Builder/1.0',
             '--header','Accept: application/octet-stream','--max-filesize',str(length),
             '--output',str(part)]
        if 0<offset<length:cmd+=['--continue-at',str(offset)]
        cmd+=['--url',source]
        try:
            with subprocess.Popen(cmd,creationflags=subprocess.CREATE_NO_WINDOW) as p:
                previous=offset
                while p.poll() is None:
                    try:p.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        n=part.stat().st_size if part.exists() else 0
                        if n>previous:
                            if transfers:transfers.update(key,n,n-previous)
                            status(28,f'Downloading {key}   {n/1048576:.0f} / {length/1048576:.0f} MB')
                            previous=n
            if p.returncode==0:return
            status(28,f'Windows HTTPS failed for {key} on {host} (curl {p.returncode})')
        except FileNotFoundError:
            status(28,'Windows HTTPS helper unavailable')
            break
    raise OSError('Windows HTTPS download failed')

def download(key,url,part,length,offset,transfers):
    if urlsplit(url).scheme!='https':raise ValueError('Unsafe download URL')
    req=urllib.request.Request(url,headers={'User-Agent':'PC-Builder/1.0'})
    if offset:req.add_header('Range',f'bytes={offset}-')
    try:
        response=urllib.request.build_opener(SecureRedirect()).open(req,timeout=120)
    except (urllib.error.URLError,ssl.SSLCertVerificationError) as error:
        cert=getattr(error,'reason',error)
        if not isinstance(cert,ssl.SSLCertVerificationError):raise
        host=urlsplit(url).hostname
        status(28,f'Certificate error for {key} from {host}: {cert.verify_message}')
        try:
            windows_download(key,url,part,length,transfers)
        except OSError as failure:
            raise CertificateFailure(f'{key} ({host}): {cert.verify_message}') from failure
        return
    with response as r:
        if r.status==200:offset=0
        elif r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {offset}-'):raise OSError('Unexpected download range')
        t=0
        with part.open('ab' if offset else 'wb') as out:
            while block:=r.read(1048576):
                offset+=len(block)
                if offset>length:raise ValueError('Download exceeds expected size')
                out.write(block)
                if transfers:transfers.update(key,offset,len(block))
                if time.monotonic()-t>1:
                    status(28,f'Downloading {key}   {offset/1048576:.0f} / {length/1048576:.0f} MB')
                    t=time.monotonic()

class CertificateFailure(Exception):pass

class Transfers:
    """Track only the outstanding bytes of concurrent, resumable downloads."""
    def __init__(self,keys):
        import threading
        self.lock=threading.Lock()
        self.sizes={k:DEPS[k][2] for k in keys}
        self.start=self.last=time.monotonic()
        self.received=0
        for key in keys:
            part=CACHE/(key+'.partial')
            if part.exists() and part.stat().st_size<self.sizes[key]:
                self.sizes[key]-=part.stat().st_size
    def update(self,key,offset,read=0):
        with self.lock:
            self.sizes[key]=DEPS[key][2]-offset
            self.received+=read
            now=time.monotonic()
            if now-self.last<1 or now-self.start<2 or not self.received:return
            self.last=now
            from estimate import report
            report(sum(self.sizes.values())*(now-self.start)/self.received,'download')
def installer(key):
    return CACHE/(key+('.zip' if key=='model' else '.whl'))

def get(key,transfers=None):
    url,sha,length=DEPS[key]
    file=installer(key)
    part=file.with_suffix('.partial')
    if file.exists() and file.stat().st_size==length and digest(file)==sha:
        if transfers:transfers.update(key,length)
        return file
    for attempt in range(4):
        try:
            offset=part.stat().st_size if part.exists() else 0
            if offset>=length:offset=0
            download(key,url,part,length,offset,transfers)
            if part.stat().st_size!=length or digest(part)!=sha:raise OSError('Download verification failed')
            if transfers:transfers.update(key,length)
            part.replace(file)
            return file
        except CertificateFailure as failure:
            print('#certificate '+str(failure),flush=True)
            raise
        except OSError:
            if attempt==3:raise
            time.sleep(2**attempt)
def gpu_name():
    # Query the same visible device that enhance.py would use as cuda:0,
    # before choosing or downloading a PyTorch wheel.
    try:
        driver=ctypes.WinDLL('nvcuda.dll',winmode=0x800)  # System32
        dev=ctypes.c_int()
        name=ctypes.create_string_buffer(256)
        if (driver.cuInit(0)==0 and driver.cuDeviceGet(ctypes.byref(dev),0)==0
                and driver.cuDeviceGetName(name,len(name),dev)==0):
            return name.value.decode('ascii','replace')
    except (OSError,AttributeError):pass
    return ''

def torch_package(name):
    if not name:return 'torch_cpu'
    if re.search(r'\bGTX[ -]*(?:9\d{2}|10\d{2})(?!\d)',name,re.I):
        status(27,f'{name}  /  CPU compatibility mode for HD textures and movies')
        return 'torch_cpu'
    return 'torch_cu128'


# DirectML uses DXGI enumeration order, which can differ from WMI or the
# desktop's primary display. Keep the actual index on hybrid laptops.
def dxgi_adapters():
    from ctypes import (Structure,c_uint32,c_size_t,c_long,c_wchar,c_void_p,
                        POINTER,byref,cast,WINFUNCTYPE,c_ubyte)
    import uuid
    class Description(Structure):
        _fields_=[('name',c_wchar*128),('vendor',c_uint32),('device',c_uint32),
                  ('subsystem',c_uint32),('revision',c_uint32),('dedicated',c_size_t),
                  ('system',c_size_t),('shared',c_size_t),('luid',c_uint32*2),('flags',c_uint32)]
    def method(obj,slot,*args):
        table=cast(obj,POINTER(POINTER(c_void_p))).contents
        return WINFUNCTYPE(c_long,c_void_p,*args)(table[slot])
    factory=c_void_p()
    iid=(c_ubyte*16).from_buffer_copy(uuid.UUID('770aae78-f26f-4dba-a829-253c83d1b387').bytes_le)
    dll=ctypes.WinDLL('dxgi.dll',winmode=0x800)
    create=dll.CreateDXGIFactory1
    create.argtypes=[c_void_p,POINTER(c_void_p)]
    create.restype=c_long
    if create(byref(iid),byref(factory))!=0:return []
    devices=[]
    try:
        enum=method(factory,12,c_uint32,POINTER(c_void_p))
        for index in range(32):
            adapter=c_void_p()
            if enum(factory,index,byref(adapter))!=0:break
            try:
                desc=Description()
                if method(adapter,10,POINTER(Description))(adapter,byref(desc))==0 and not desc.flags&2:
                    devices.append((index,desc.vendor,desc.dedicated,desc.name))
            finally:method(adapter,2)(adapter)
    finally:method(factory,2)(factory)
    return devices

def radeon_device(devices):
    # A CUDA machine, even with its driver temporarily unavailable, retains
    # the previous policy. Never divert a GeForce + Radeon iGPU to the iGPU.
    if any(vendor==0x10de for _,vendor,_,_ in devices):return None
    return max((d for d in devices if d[1]==0x1002),key=lambda d:d[2],default=None)

def hip_python():
    # Windows PyTorch/ROCm is distributed for a different Python ABI. Only
    # start an installed HIP environment, never import its DLLs into Python 3.14.
    import winreg
    candidates=[]
    custom=os.environ.get('Y3_ROCM_PYTHON')
    if custom:candidates.append(Path(custom))
    candidates.extend([RUNTIME/'ROCm'/'Scripts'/'python.exe',RUNTIME/'ROCm'/'python.exe'])
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive,r'Software\Python\PythonCore\3.12\InstallPath') as key:
                candidates.append(Path(winreg.QueryValueEx(key,'')[0])/'python.exe')
        except OSError:pass
    for exe in candidates:
        if not exe.is_absolute() or exe.name.lower()!='python.exe' or not exe.is_file():continue
        if custom and exe==Path(custom):return exe
        base=exe.parent.parent if exe.parent.name.lower()=='scripts' else exe.parent
        try:version=(base/'Lib/site-packages/torch/version.py').read_text('utf8')
        except (OSError,ValueError):continue
        if re.search(r"""(?m)^hip(?:\s*:[^=]+)?\s*=\s*['"]\d""",version):return exe
    return None

def dml_packages():
    # Separate, immutable dependency set. A failed transfer never marks the
    # install ready or modifies the Python packages used by the CPU/CUDA path.
    import tempfile
    keys=sorted(k for k in DEPS if k.startswith('dml_'))
    identity=hashlib.sha256(''.join(DEPS[k][1] for k in keys).encode()).hexdigest()
    dest=RUNTIME/('DirectML-'+identity[:16])
    def complete():
        marker=dest/'.ready'
        return marker.is_file() and marker.read_text('ascii')==identity
    if complete():return dest
    CACHE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RUNTIME,prefix='dml-',ignore_cleanup_errors=True) as tmp:
        stage=Path(tmp)/'packages'
        transfers=Transfers(keys)
        from concurrent.futures import ThreadPoolExecutor,as_completed
        fresh={k for k in keys if not installer(k).exists()}
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs={pool.submit(get,k,transfers):k for k in keys}
            for job in as_completed(jobs):
                with zipfile.ZipFile(job.result()) as z:z.extractall(stage)
        (stage/'.ready').write_text(identity,encoding='ascii')
        try:stage.rename(dest)
        except FileExistsError:
            if not complete():raise
    # Only release new downloads after the entire set was installed.
    for k in fresh:
        try:installer(k).unlink()
        except OSError:pass
    print('#eta download 0',flush=True)
    return dest

def setup(movies=True):
    CACHE.mkdir(parents=True,exist_ok=True)
    name=gpu_name()
    torch=torch_package(name)
    global RADEON
    RADEON=None
    if not name:
        try:RADEON=radeon_device(dxgi_adapters())
        except (OSError,ValueError,AttributeError) as exc:print('DXGI detection unavailable:',exc,flush=True)
    packages=RUNTIME/'Packages'
    lib=RUNTIME/torch
    model=RUNTIME/'Models'/'realesr-animevideov3-x4.bin'
    ffmpeg=RUNTIME/'ffmpeg.exe'
    def pending(k):
        _,sha,_=DEPS[k]
        if k.startswith('dml_') or k=='python' or k.startswith('torch_') and k!=torch or k=='imageio-ffmpeg' and not movies:return False
        output=lib if k==torch else packages
        marker=output/('.'+k+'.ready')
        if marker.is_file() and marker.read_text()==sha:
            if k=='model' and not model.exists() or k=='imageio-ffmpeg' and not ffmpeg.exists():pass
            else:return False
        return True
    # Start the largest transfer early, but serialize installation into shared directories.
    from concurrent.futures import ThreadPoolExecutor,as_completed
    with ThreadPoolExecutor(max_workers=4) as pool:
      keys=[k for k in sorted(DEPS,key=lambda k:-DEPS[k][2]) if pending(k)]
      fresh={k for k in keys if not installer(k).exists()}
      transfers=Transfers(keys)
      jobs={pool.submit(get,k,transfers):k for k in keys}
      for job in as_completed(jobs):
        k=jobs[job]
        _,sha,_=DEPS[k]
        source=job.result()
        output=lib if k==torch else packages
        marker=output/('.'+k+'.ready')
        status(28,'Installing '+k)
        output.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(source) as z:
            if k in ('model','imageio-ffmpeg'):
                dest=model if k=='model' else ffmpeg
                name=next(n for n in z.namelist() if n.endswith('/'+model.name if k=='model' else '.exe'))
                dest.parent.mkdir(parents=True,exist_ok=True)
                temp=dest.with_suffix('.partial')
                with z.open(name) as a,temp.open('wb') as b:shutil.copyfileobj(a,b)
                temp.replace(dest)
            else:
                z.extractall(output)
        marker.write_text(sha)
        # The installed library and its verified marker are the reusable copy.
        # Never purge a player's old cache, or discard an interrupted transfer.
        if k in fresh:
            try:source.unlink()
            except OSError:pass
    if keys:print("#eta download 0",flush=True)
    os.environ.update(Y3_MODEL=str(model),Y3_FFMPEG=str(ffmpeg),TORCH_HOME=str(RUNTIME/'TorchCache'))
    sys.path[:0]=[str(BASE),str(packages),str(lib)]
    global dll
    dll=os.add_dll_directory(str(ROOT))
if __name__=='__main__':
    setup()
    import numpy, zstandard, graphics, video, scan, unpack
    from enhance import Anime
    net=Anime()
    assert net.video([numpy.zeros((20,30,3),numpy.uint8)]).shape==(1,80,120,3)
    print('Dependencies ready',net.dev)
