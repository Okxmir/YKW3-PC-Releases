import hashlib, json, os, shutil, urllib.request, zipfile, tempfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
RUNTIME=Path(os.environ['Y3_HOME'])/'Runtime'
RADEON=None
def status(percent,msg):
    print(f'@{percent} {msg}',flush=True)
def digest(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def setup(movies=True):
    model=RUNTIME/'Models'/'realesr-animevideov3-x4.bin'
    if not model.is_file():
        model.parent.mkdir(exist_ok=True,parents=True)
        status(27,'Downloading the verified HD model')
        url,sha,length=json.loads((BASE/'downloads.json').read_text('utf8'))['model']
        # The upstream archive contains several platforms' data. Only model weights are used.
        with tempfile.TemporaryDirectory(dir=model.parent) as tmp:
            archive=Path(tmp)/'model.zip'
            with urllib.request.urlopen(url,timeout=90) as response,archive.open('wb') as out:
                if not response.url.startswith('https://'):raise ValueError('Unsafe redirect')
                while block:=response.read(1048576):
                    if out.tell()+len(block)>length:raise ValueError('Unexpected model length')
                    out.write(block)
            if archive.stat().st_size!=length or digest(archive)!=sha:raise ValueError('Invalid model download')
            with zipfile.ZipFile(archive) as z:
                name=next(f for f in z.namelist() if f.endswith('/'+model.name))
                data=Path(tmp)/'weights'
                data.write_bytes(z.read(name))
                data.replace(model)
    os.environ.update(Y3_MODEL=str(model),Y3_FFMPEG=shutil.which('ffmpeg') or 'ffmpeg',TORCH_HOME=str(RUNTIME/'TorchCache'))
