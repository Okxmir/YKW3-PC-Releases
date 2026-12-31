import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from Gpu import *
from PIL import Image
import io,zlib,subprocess
import zstandard as z
import statistics
dll=os.add_dll_directory(str(here/'Kit'))
sys.path.insert(0,str(here/'Kit/Builder'))
import textures as t, movies,sheets
def samples():
 jobs={}
 groups={}
 seen=set()
 with t.RAW.open('rb') as raw:
  for row in t.load_index():
   scale,strength,kind=t.choose(row)
   area=row['w']*row['h']
   if not 8192<=area<=65536 or row['hash'] in seen or kind in jobs:continue
   if kind=='art' and row['w']!=128:continue
   key=(kind,row['w'],row['h'],strength,scale)
   group=groups.setdefault(key,[])
   group.append(row)
   seen.add(row['hash'])
   if len(group)==min(8,162000//area):
    images=[t.open_image(raw,r) for r in group]
    jobs[kind]=(images,scale,strength,kind,True)
   if len(jobs)==6:break
 assert len(jobs)>=5
 return jobs
def testnet():
 cpu=m.Anime()
 gpu=m.Anime()
 # Invoke the real production selection probe directly on the test GPU.
 # Normal launcher detection keeps this machine on CUDA.
 adapter=b.dxgi_adapters()[0]
 assert b.radeon_device(b.dxgi_adapters()) is None
 gpu.providers=m._providers(adapter)
 gpu._select()
 assert gpu.accelerator and gpu.accelerator.kind=='DirectML'
 return cpu,gpu
def packed(net,jobs):
 results=[]
 for k,v in jobs.items():
  images,scale,_,_,_=v
  w,h=images[0].size
  pack=[]
  for pixels in net.textures(*v):
   key=(0,h,w,0)
   body,flag=t.compress(key,scale,pixels)
   pack.append((body,(*key,scale,0,len(body),flag)))
  results.append(pack)
 return results
def movie(net,rgb):
 data=net.video(list(rgb),.85)
 return data,[movies.jpeg(px,95) for px in data]
def decode(a):
 body,crc=a
 assert zlib.crc32(body)==crc
 if body[:2]!=b'\xff\xd8':body=z.ZstdDecompressor().decompress(body)
 return np.asarray(Image.open(io.BytesIO(body)).convert('RGB'))
def compare(a,b,name,lossy=False):
 assert a.shape==b.shape and a.dtype==b.dtype==np.uint8
 delta=np.abs(a.astype(np.int16)-b)
 print(name,a.shape,'max',delta.max(),'mean',round(delta.mean(),6),'changed',round(np.mean(delta>0)*100,5),'%',flush=True)
 if a.shape[-1]==4:assert not delta[...,3].any()
 if lossy:assert delta.mean()<=.15 and np.max(delta)<=24
 else:assert np.max(delta)<=1 and delta.mean()<.01
def bench():
 cpu,gpu=testnet()
 jobs=samples()
 rgb=np.frombuffer(subprocess.check_output([str(here/'Lab/Runtime/ffmpeg.exe'),'-v','error','-xerror','-i',str(t.WORK/'Source/romfs/mov/yw3_evbt_0100.moflex'),'-ss','5','-frames:v','3','-an','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(-1,240,400,3)
 assert rgb.shape==(3,240,400,3)
 print('textures',sum(len(t[0]) for t in jobs.values()))
 for fn,data in ((packed,jobs),(movie,rgb)):
  outputs=[]
  for net in (cpu,gpu):
   times=[]
   for run in range(3):
    start=time.perf_counter()
    result=fn(net,data)
    times.append(round(time.perf_counter()-start,4))
    assert gpu.accelerator and gpu.accelerator.kind=='DirectML'
   outputs.append(result)
   print(fn.__name__,net.accelerator.kind if net.accelerator else 'CPU',times,'median',statistics.median(times),flush=True)
  a,c=outputs
  if fn==movie:
   compare(a[0],c[0],'raw movie')
   compare(np.stack(list(map(decode,a[1]))),np.stack(list(map(decode,c[1]))),'JPEG 95',True)
  else:
   for k,x,y in zip(jobs,a,c,strict=True):
    read=lambda p:np.stack([sheets.read(io.BytesIO(body),row) for body,row in p])
    compare(read(x),read(y),k)
 # An actual disappearing helper must replay the current batch via CPU.
 gpu.accelerator.process.terminate()
 gpu.accelerator.process.wait(timeout=10)
 sample=next(v for k,v in jobs.items() if k=='art')
 assert np.array_equal(cpu.textures(*sample),gpu.textures(*sample)) and gpu.accelerator is None
 print('Recovery passed')
if __name__=='__main__':bench()

