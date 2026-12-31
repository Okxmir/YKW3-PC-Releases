from pathlib import Path
import os,json,time,subprocess,struct,zlib,hashlib
import numpy as np
from types import SimpleNamespace
from codec import EXTRACT,ANALYSIS,tex_hash,WORK
from render import LANG,COMMON,LOCAL,log,digest
from streams import frames,split
from movies import HEADER,ENTRY,jpeg
import timeline,movies,calibrate,estimate
def alternate(name,info,net,dest,skip=False,rate=None):
 target=dest/(name+'.yvc')
 if not info['variants']or target.exists():return
 if skip:return
 data=calibrate.inspect(name,calibrate.prepare(name))
 temp=target.with_suffix('.yvc.partial')
 with temp.open('wb') as f:
  f.write(HEADER.pack(b'YWHDVC02',len(data),ENTRY.size));f.write(bytes(len(data)*ENTRY.size))
  entries=[]
  for group in range(0,len(data),16):
   rows=data[group:group+16]
   cmd=[os.environ['Y3_FFMPEG'],'-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','yuv420p',
         '-s','400x240','-i','pipe:0','-an','-fps_mode','passthrough',
         '-pix_fmt','rgb24','-c:v','rawvideo','-threads','1','-f','rawvideo','pipe:1']
   buf=subprocess.run(cmd,input=b''.join(rows),stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW).stdout
   rgb=np.frombuffer(buf,np.uint8).reshape((len(rows),240,400,3))
   for k in range(0,len(rows),4):
    result=net.video(list(rgb[k:k+4]),.85)
    for im in result:
     y,u,v,i,j=info['variants'][len(entries)]
     body,crc=jpeg(im,95)
     entries.append(ENTRY.pack(y,u,v,f.tell(),len(body),i,j,crc))
     f.write(body)
     if rate:rate.add(1)
  assert len(entries)==len(data)
  f.seek(HEADER.size);f.write(b''.join(entries))
 temp.rename(target);log('Alternate frames ready',name,len(data))
def selected():
 return {n:a for n,a in calibrate.INDEX.items()if not n.startswith('yw3_evop_0103_')or n.endswith('_'+LANG)}
def prepare_indexes():
 for name,info in selected().items():
  dest=LOCAL if '0103' in name else COMMON
  if (dest/(name+'.yhv')).exists() and (dest/(name+'.yht')).exists():continue
  log('Indexing',name)
  timeline.build(name,info,dest)
def build(net,names=None,skip=False):
 selected_movies=selected()
 order=names or sorted(selected_movies,key=lambda n:('evlg' not in n, '0103' not in n,selected_movies[n]['frames']))
 remaining=estimate.frames_left({n:selected_movies[n] for n in order},COMMON,LOCAL)
 rate=estimate.Rate(sum(k for name,k in remaining.items() if not skip or not name.endswith('.alt')))
 for i,n in enumerate(order):
  log('@'+str(65+28*i//len(order)),'Rendering movie',i+1,'of',len(order))
  info=selected_movies[n]
  dest=LOCAL if '0103' in n else COMMON
  dest.mkdir(exist_ok=True,parents=True)
  if not (dest/(n+'.yhv')).exists() or not (dest/(n+'.yht')).exists():
   timeline.build(n,info,dest)
  movies.build(n,info,net,SimpleNamespace(sortie=dest,rate=rate,forecast=remaining.get(n,0),cpu=4,qualite=95,force=.85,batch=4 if '0103' in n and LANG!='en' else 3))
  alternate(n,info,net,dest,skip,rate)
  log('Video complete',n)
if __name__=='__main__':
 from enhance import Anime
 build(Anime())
