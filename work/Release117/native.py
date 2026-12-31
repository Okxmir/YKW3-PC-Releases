from bench import *
import ctypes as C,movies
dll_dir=os.add_dll_directory(str(here/'Kit'))
lib=C.CDLL(str(here/'Compiled/Test.dll'))
p,n=C.c_void_p,C.c_size_t
lib.tex.argtypes=[p,n,C.c_int,p,n,n]
lib.frame.argtypes=[p,n,p]
lib.tex.restype=lib.frame.restype=C.c_double
def test_texture(r,px,data):
 new,flag=tx.compress(r[:4],r[4],px)
 row=r[1]*r[4]*4
 buf=np.empty_like(px)
 times=[]
 for val,fmt in [(data,1),(new,flag)]:
  elapsed=lib.tex(val,len(val),fmt,buf.ctypes.data,row,buf.size)
  assert elapsed>=0 and np.array_equal(buf.reshape(px.shape[1],px.shape[0],4).transpose(1,0,2),px)
  times.append(elapsed)
 return len(data),len(new),*times
def check_frames(count):
 orig=module('movies')
 total=[]
 oldbuf=np.empty((960,1600,4),dtype='u1')
 newbuf=np.empty_like(oldbuf)
 for i,(rgb,_) in enumerate(film(count)):
  args=[]
  for enc,buf in [(orig.jpeg,oldbuf),(movies.jpeg,newbuf)]:
   t=time.perf_counter()
   body,crc=enc(rgb,95)
   elapsed=time.perf_counter()-t
   assert zlib.crc32(body)==crc
   dt=lib.frame(body,len(body),buf.ctypes.data)
   assert dt>=0
   args.extend([len(body),elapsed,dt])
  total.append(args)
  assert np.array_equal(oldbuf,newbuf),i
 assert lib.frame(b'invalid',7,newbuf.ctypes.data)==-1
 a=np.array(total)
 print('movie',len(a),a.sum(0),1-a[:,3:].sum(0)/a[:,:3].sum(0),'p95',np.percentile(a[:,[2,5]],95,axis=0),flush=True)
if __name__=='__main__':
 for h,w in ((4,4),(12,4),(8,12),(16,16),(32,64),(84,1024),(64,3)):
  px=np.random.default_rng(h).integers(0,256,(h,w*4,4),dtype='u1')
  key=(0,h//4,w,0,4)
  buf=np.empty_like(px)
  data,_=module('textures').compress(key[:4],4,px)
  test_texture(key,px,data)
  assert lib.tex(data,len(data)-1,1,buf.ctypes.data,h*4,buf.size)<0
  assert lib.tex(data,len(data),3,buf.ctypes.data,h*4,buf.size)<0
 a=np.array([test_texture(*row) for row in textures(int(sys.argv[1]))])
 print('texture',len(a),a.sum(0),1-a.sum(0)[1::2]/a.sum(0)[::2],np.percentile(a[:,2:],95,axis=0),flush=True)
 check_frames(25)
