from pathlib import Path
import sys,os,time,subprocess,hashlib
here=Path(__file__).parent
rt=Path(os.environ['TEST_RT'])
kit=here/'Kit/Builder' if 'new' in sys.argv else Path(os.environ['OLD_BUILDER'])
sys.path[:0]=[str(kit),str(rt/'Packages'),str(rt/'torch_cu128' if 'cuda' in sys.argv else here/'CPU')]
dlls=os.add_dll_directory(str(kit.parent))
import bootstrap as b
assert b.torch_package('NVIDIA GeForce GTX 1080 Ti')=='torch_cpu'
assert b.torch_package('NVIDIA GeForce GTX 970')=='torch_cpu'
assert b.torch_package('NVIDIA GeForce RTX 3080 Ti')=='torch_cu128'
assert b.torch_package('')=='torch_cpu'
import enhance,torch,numpy as np,textures as t
if __name__=='__main__':
 net=enhance.Anime()
 assert (net.dev.type=='cuda')==('cuda' in sys.argv)
 jobs={}
 with t.RAW.open('rb') as raw:
  for row in t.load_index():
   scale,strength,kind=t.choose(row)
   if kind in jobs or not 2048<=row['w']*row['h']<=65536:continue
   image=t.open_image(raw,row)
   jobs[kind]=([image],scale,strength,kind,True)
   if len(jobs)==7:break
 assert len(jobs)>=5
 rgb=np.frombuffer(subprocess.check_output([str(rt/'ffmpeg.exe'),'-v','error','-xerror','-i',str(t.WORK/'Source/romfs/mov/yw3_evbt_0100.moflex'),'-ss','5','-frames:v','3','-an','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(-1,240,400,3)
 assert len(rgb)==3 and rgb.std()>10
 print('video',rgb.shape,rgb.std())
 outputs={k:net.textures(*v) for k,v in jobs.items()}
 outputs['movie']=net.video(list(rgb),.85)
 if 'new' not in sys.argv:np.savez(here/('cuda' if 'cuda' in sys.argv else 'cpu'),**outputs)
 else:
  ref=np.load(here/('cuda.npz' if 'cuda' in sys.argv else 'cpu.npz'))
  for k,o in outputs.items():assert np.array_equal(o,ref[k]),k
 print('Passed:',list(outputs),flush=True)

