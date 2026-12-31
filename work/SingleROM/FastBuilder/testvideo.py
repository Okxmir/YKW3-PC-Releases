import sys,os,time,json,hashlib
from pathlib import Path
rt=Path(os.environ['RENDER']);lab=Path(os.environ['LAB']);qa=Path(os.environ['QA'])
sys.path[:0]=[os.environ['BUILD'],str(rt/'Packages'),str(rt/'torch_cu128')]
handles=[os.add_dll_directory(str(Path(os.environ['BUILD']).parent))]
import codec
codec.EXTRACT=lab/'fr/Source/romfs'
codec.ANALYSIS.mkdir(exist_ok=True,parents=True)

import video,textures,runpy,statistics
from enhance import Anime
import numpy as np
old=runpy.run_path(os.environ['OLD']+'/textures.py')
pix=np.random.default_rng(42).integers(0,256,(640,1024,4),dtype='uint8')
for im in [pix,pix[:300,4:300],pix[:32,:39,:],pix.transpose(1,0,2)]:
 for pad in (0,15):
  key=(0,im.shape[0]+pad,im.shape[1]+pad,0)
  assert old['compress'](key,1,im)==textures.compress(key,1,im)
for fn in [old['compress'],textures.compress]:
 times=[]
 for i in range(20):
  t=time.perf_counter()
  fn((1,640,1024,1),1,pix)
  times.append(time.perf_counter()-t)
 print('median ms',statistics.median(times)*1000)
video.build(Anime(),['yw3_evlg_0000'])

