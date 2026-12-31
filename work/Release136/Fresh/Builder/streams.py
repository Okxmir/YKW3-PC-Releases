"""Mobiclip - image-by-image index. Synchronization on the image delivered by the game, without any other clock."""
import subprocess,json,sys,time,collections
from pathlib import Path
import numpy as np
from codec import EXTRACT,ANALYSIS,WORK,tex_hash

def frames(path,info,pix='yuv420p'):
    stride=info['width']*info['height']*(3 if pix=='rgb24' else 3)/ (1 if pix=='rgb24' else 2)
    cmd=[__import__('os').environ['Y3_FFMPEG'],'-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0','-an','-fps_mode','passthrough',
        '-pix_fmt',pix,'-c:v','rawvideo','-threads','1','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,bufsize=2**20) as p:
        for i in range(info['frames']):
            data=p.stdout.read(int(stride))
            if len(data)!=int(stride): raise IOError(f'{path.name} image {i}, {len(data)} octets')
            yield data
        if p.stdout.read(1) or p.wait()!=0: raise IOError(f'{path} nombre d’images ou décodage')
def split(data,h):
    n=h*400
    y,u,v=data[:n],data[n:n+n//4],data[n+n//4:]
    yield y,u,v
    if h==480:
        for k in (0,1):
            yield y[k*96000:k*96000+96000],u[k*24000:k*24000+24000],v[k*24000:k*24000+24000]
