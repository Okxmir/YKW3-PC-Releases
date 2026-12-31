from pathlib import Path
import sys,os,struct,io,zlib,hashlib
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).parent
rt=Path(sys.executable).parent.parent
kit=here/'Kit'
os.environ.update(Y3_LANGUAGE='fr',Y3_WORK=str(here),Y3_PACK=str(here/'Maint/Assets'),Y3_MODEL=str(rt/'Models/realesr-animevideov3-x4.bin'))
sys.path[:0]=map(str,[here,kit/'Builder',rt/'Packages',rt/'torch_cu128'])
path=os.add_dll_directory(str(kit))
import numpy as np
from PIL import Image
import zstandard as z
import textures as tx, sheets, overlays,render,graphics,video,movies
from bench import module,packs
from native import lib
for f in (here/'Prior').rglob('*.yhd'):
 with f.open('rb') as old,(here/'Maint/Assets'/f.relative_to(here/'Prior')).open('rb') as new:
  a=sheets.entries(old);b=sheets.entries(new)
  assert len(a)==len(b)
  for r,s in zip(a,b):
   assert r[:5]==s[:5] and np.array_equal(overlays.load_pixels(old,r),overlays.load_pixels(new,s))
assert (here/'Maint/Assets/Common/Labels.yhd').read_bytes()==(packs/'Common/Fonts.yhd').read_bytes()
print('Checked all compacted textures; unrecognized file intact.')
def frames(p):
 with p.open('rb') as f:
  magic,n,sz=movies.HEADER.unpack(f.read(movies.HEADER.size))
  assert magic==movies.MAGIC
  for r in list(movies.ENTRY.iter_unpack(f.read(n*sz))):
   f.seek(r[3]);body=f.read(r[4]);assert zlib.crc32(body)==r[-1]
   yield r[:3]+r[5:7],body
logo='Common/yw3_evlg_0000.yhv'
pics=[]
for (k,before),(k2,after) in zip(frames(packs/logo),frames(here/'Maint/Assets'/logo),strict=True):
 assert k==k2
 old=np.empty((960,1600,4),'u1')
 new=np.empty_like(old)
 assert lib.frame(before,len(before),old.ctypes.data)>=0 and lib.frame(after,len(after),new.ctypes.data)>=0 and np.array_equal(old,new)
 if len(pics)<8 and np.std(old[:,:,0])>5:pics.append(np.asarray(Image.fromarray(old[:,:,:3]).resize((400,240))))
print('Logo verified via engine decoder, inputs',len(pics))
from enhance import Anime
net=Anime()
print('Device',net.dev)
old=module('movies')
src=list(net.video(pics[:3],.85))+[np.zeros((960,1600,3),'u1'),np.full((960,1600,3),255,'u1')]+list(net.video(pics[3:6],.85))
with ThreadPoolExecutor(max_workers=4) as pool:
 jobs=[pool.submit(movies.jpeg,im,95) for im in src*2]
 for im,job in zip(src*2,jobs):
  a=old.jpeg(im,95)[0];b=job.result()[0]
  aa=np.empty((960,1600,4),'u1');bb=np.empty_like(aa)
  assert lib.frame(a,len(a),aa.ctypes.data)>=0 and lib.frame(b,len(b),bb.ctypes.data)>=0 and np.array_equal(aa,bb)
print('Parallel movie encoding exact')
inputs=[np.array(Image.fromarray(p).resize((64,64)).convert('RGBA')) for p in pics[:3]]
out=net.textures(inputs,4,.87,'art',False)
for im in out:
 data,flag=tx.compress((0,64,64,0),4,im)
 assert flag==2 and np.array_equal(sheets.read(io.BytesIO(data),(0,64,64,0,4,0,len(data),flag)),im)
print('GPU texture roundtrip exact')
