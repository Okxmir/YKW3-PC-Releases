from urllib.request import urlopen,Request
from pathlib import Path
import re, json, concurrent.futures,hashlib,sys,os
root=Path(os.environ['HD_LIB'])
def get(url):
 with urlopen(Request(url,headers={'User-Agent':'Y3build/1.0'}),timeout=45)as r: return r.read()
def wheel(pkg):
 n,v=pkg.split('==')
 if n=='torch':
  tag='cu128'if v.endswith('cu128')else'cpu'
  text=get('https://download.pytorch.org/whl/'+tag+'/torch/').decode()
  target='torch-'+v.replace('+','%2B')+'-cp314-cp314-win_amd64.whl'
  links=re.findall('href="([^"]+)"',text)
  matches=[l for l in links if target.lower() in l.lower()]
  if len(matches)!=1: print('MISS',target,[l[:126] for l in links if '2.11.0' in l and 'cp314-cp314-win' in l][:3]);return
  url,sha=matches[0].split('#sha256=')
  if url.startswith('/'):url='https://download.pytorch.org'+url
  return n+'_'+tag,url,sha,0
 if n=='python':
  file='python-'+v+'-embed-amd64.zip'
  url='https://www.python.org/ftp/python/'+v+'/'+file
  data=get(url);(root/file).write_bytes(data);return n,url,hashlib.sha256(data).hexdigest(),len(data)
 data=json.loads(get('https://pypi.org/pypi/'+n+'/'+v+'/json'))
 matches=[r for r in data['urls']if r['filename'].endswith(('cp314-cp314-win_amd64.whl','py3-none-any.whl','py2.py3-none-any.whl','py3-none-win_amd64.whl','py2.py3-none-win_amd64.whl'))]
 if len(matches)!=1:print('MISS',pkg,[r['filename']for r in data['urls']if 'win_amd64' in r['filename']or r['filename'].endswith('any.whl')][:4]);return
 r=matches[0]
 return n,r['url'],r['digests']['sha256'],r['size']
pkgs='python==3.14.6 torch==2.11.0+cu128 torch==2.11.0+cpu numpy==2.5.5 Pillow==11.3.0 zstandard==0.25.0 filelock==3.20.3 typing_extensions==4.15.0 sympy==1.14.0 mpmath==1.3.0 networkx==3.6.1 Jinja2==3.1.6 MarkupSafe==3.0.3 fsspec==2026.1.0 setuptools==80.9.0 imageio-ffmpeg==0.6.0'.split()
out={}
with concurrent.futures.ThreadPoolExecutor(5)as pool:
 jobs={pkg:pool.submit(wheel,pkg) for pkg in pkgs}
 for p,job in jobs.items():
  try:
   rec=job.result()
   if rec:
    k,url,sha,size=rec;out[k]=[url,sha,size];print(k,size,url.split('/')[-1][:82],flush=True)
  except Exception as e:print(p,repr(e),flush=True)
(root/'deps.json').write_text(json.dumps(out,indent=2))
