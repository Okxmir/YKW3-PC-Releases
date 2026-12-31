from baseline import *
import importlib.util
source('Release117')
import textures as tx, sheets, overlays,codec
def module(name):
 s=importlib.util.spec_from_file_location('legacy'+name,here.parent/'Release116/Kit/Builder'/(name+'.py'))
 m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
if __name__=='__main__':
 old=module('textures')
 stats=np.zeros((4,2));count=0
 for r,px,data in textures(int(sys.argv[1])):
  count+=1
  for i,level in enumerate((0,1,2,3)):
   if level:tx.LOCAL.enc=z.ZstdCompressor(level=level,write_checksum=True)
   t=time.perf_counter()
   body,flag=(tx if level else old).compress(r[:4],r[4],px)
   stats[i]+=(len(body),time.perf_counter()-t)
   if level==2 or i==0:
    assert np.array_equal(sheets.read(io.BytesIO(body),(*r[:5],0,len(body),flag)),px)
  if count%40==0:print(count,stats,flush=True)
 print(count,stats,1-stats/stats[0])
