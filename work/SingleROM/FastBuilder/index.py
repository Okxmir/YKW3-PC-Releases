import sys,os,time,json,hashlib
from pathlib import Path
rt=Path(os.environ['RENDER']);lab=Path(os.environ['LAB']);qa=Path(os.environ['QA'])
sys.path[:0]=[os.environ['BUILD'],str(rt/'Packages'),str(rt/'torch_cu128')]
handles=[os.add_dll_directory(str(Path(os.environ['BUILD']).parent))]
import codec
codec.EXTRACT=lab/'fr/Source/romfs'
codec.ANALYSIS.mkdir(exist_ok=True,parents=True)

import video
t=time.perf_counter()
video.prepare_indexes()
print('seconds',time.perf_counter()-t)

