import sys,os,time,json,hashlib
from pathlib import Path
rt=Path(os.environ['RENDER']);lab=Path(os.environ['LAB']);qa=Path(os.environ['QA'])
sys.path[:0]=[os.environ['BUILD'],str(rt/'Packages'),str(rt/'torch_cu128')]
handles=[os.add_dll_directory(str(Path(os.environ['BUILD']).parent))]
import codec
codec.EXTRACT=lab/'fr/Source/romfs'
codec.ANALYSIS.mkdir(exist_ok=True,parents=True)

import launcher
from PIL import Image
for lang in ['de','es','it','en','fr']:
 launcher.create(qa/'Check',qa/'HD/Data/Work/fr',lab/'Other' if lang!='fr' else qa/'HD/Assets',lang)
 pic=Image.open(qa/'Check/Data/Artwork'/lang/'Title.png')
 print(lang,pic.size,pic.getbbox())
for p in (qa/'Rendered/Common').glob('*.yhv'):
 assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((lab/'Generated/Common'/p.name).read_bytes()).digest()
print('Movie identical')

