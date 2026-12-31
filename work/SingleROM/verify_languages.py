from pathlib import Path
import subprocess as sp,sys,os,json,hashlib
lab=Path(os.environ['LAB'])
src=Path('work/SingleROM').resolve()
dest=lab/'Generated'
out=lab/'Other'
def check(f,h):
 with f.open('rb') as g:
  sha=hashlib.file_digest(g,'sha256')
 print(f.name,sha.hexdigest()==h,sha.hexdigest(),flush=True)
rows=[r.split('\t')for r in Path('Reconstruction/config/Packs.txt').read_text('ascii').splitlines()]
for lang in ['fr','es','de','it','en']:
 work=lab/'fr' if lang=='fr' else src/'Proof'/lang
 root=dest if lang=='fr' else out
 if lang=='fr':
  path=dest/'Languages/fr/Graphics.yhp'
  if path.is_file()and not (lab/'French-first-overlay.yhp').exists():path.rename(lab/'French-first-overlay.yhp')
 else:
  (out/'Common').mkdir(parents=True,exist_ok=True)
  for p in (dest/'Common').glob('*.yhd'):
   a=out/'Common'/p.name
   if not a.exists():os.link(p,a)
 env=dict(os.environ,Y3_LANGUAGE=lang,Y3_PACK=str(root),Y3_WORK=str(work))
 print('Single source',lang,flush=True)
 code=('from render import Producer\nfrom enhance import Anime\nProducer(Anime()).build(["language"])\n'if lang!='fr' else '')+'from graphics import build\nbuild()'
 rc=sp.run([sys.executable,'-X','utf8','-u','-c',code],env=env)
 if rc.returncode:print('FAILED',lang,flush=True);continue
 for lg,f,n,h in rows:
  if lg==lang and f.endswith(('yhd','yhp')):check(root/'Languages'/lang/('Translation.yhd'if f.endswith('yhd')else 'Graphics.yhp'),h)
