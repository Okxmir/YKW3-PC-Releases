from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import json,os,zipfile,hashlib,shutil
p=Path(os.environ['HD_LIB'])
cfg=json.loads((p/'deps.json').read_text())
def get(k):
 url,sha,size=cfg[k]
 if k in ['python','torch_cu128']:return
 path=p/(k+'.whl')
 if not path.exists():
  with urlopen(url,timeout=60)as src,path.open('xb')as dst:shutil.copyfileobj(src,dst,1024*1024)
 if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError(k)
 if k.startswith('imageio'):
  with zipfile.ZipFile(path) as z:
   name,=[n for n in z.namelist()if n.endswith('.exe')]
   (p/'ffmpeg.exe').write_bytes(z.read(name))
 print(k,path.stat().st_size,flush=True)
with ThreadPoolExecutor(4)as pool:list(pool.map(get,cfg))
