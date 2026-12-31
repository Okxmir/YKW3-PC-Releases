import sys,os,time,json,hashlib
from pathlib import Path
rt=Path(os.environ['RENDER']);lab=Path(os.environ['LAB']);qa=Path(os.environ['QA'])
sys.path[:0]=[os.environ['BUILD'],str(rt/'Packages'),str(rt/'torch_cu128')]
handles=[os.add_dll_directory(str(Path(os.environ['BUILD']).parent))]
import codec
codec.EXTRACT=lab/'fr/Source/romfs'
codec.ANALYSIS.mkdir(exist_ok=True,parents=True)

import shutil
test=qa/'ETA/Partial'
src=lab/'Build Test'
shutil.copytree(Path(os.environ['BUILD']).parent,test)

for sub in ['Runtime','Assets']:
 def ignore(dir,files):
    return [s for s in files if s in ('Downloads','Fonts.yhd','Items.yhd','Accessories.yhd','Other.yhd') or s.startswith('Python-previous')]
 shutil.copytree(src/sub,test/sub,copy_function=os.link,ignore=ignore)
work=test/'Data/Work/fr'
work.mkdir(exist_ok=True,parents=True)
os.link(lab/'fr/tiles.bin',work/'tiles.bin')
shutil.copytree(lab/'fr/Index',work/'Index')
(work/'Source/romfs').mkdir(parents=True)
os.link(lab/'fr/Source/romfs/yw_a.fa',work/'Source/romfs/yw_a.fa')
(work/'source.ready').write_text('fr')
shutil.copytree(qa/'Native/Data/modules',test/'Data/modules')
shutil.copyfile(src/'Data/fr-textures.json',test/'Data/fr-textures.json')

