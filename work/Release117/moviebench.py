from bench import *
import movies
old=module('movies')
from concurrent.futures import ThreadPoolExecutor
dec=z.ZstdDecompressor()
def check(rgb):
 times=[]
 for enc in [old.jpeg,movies.jpeg]:
  start=time.perf_counter()
  body,crc=enc(rgb,95)
  times.extend([len(body),time.perf_counter()-start])
  assert zlib.crc32(body)==crc
  if enc==old.jpeg:ref=body
 if body[:2]!=b'\xff\xd8':
  body=z.ZstdDecompressor().decompress(body,allow_extra_data=False)
 if body!=ref:
  a=np.asarray(Image.open(io.BytesIO(ref)).convert('RGB'))
  b=np.asarray(Image.open(io.BytesIO(body)).convert('RGB'))
  assert np.array_equal(a,b),(len(ref),len(body),np.sum(a!=b))
 return np.array(times+[int(ref==body)])
if __name__=='__main__':
 t=np.zeros(5)
 with ThreadPoolExecutor(max_workers=4) as pool:
  for rgb,size in film(int(sys.argv[1])):t+=pool.submit(check,rgb).result()
 print('Film sizes/times old and new, byte-matches',t,'gains',1-t[2:4]/t[:2])
 rgb=np.random.default_rng(42).integers(0,256,(960,1600,1),dtype=np.uint8)
 print('gray sample',check(np.repeat(rgb,3,axis=2)))
