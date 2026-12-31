"""Mobiclip - image-by-image index. Synchronization on the image delivered by the game, without any other clock."""
import subprocess,json,sys,time,collections
from pathlib import Path
import numpy as np
from codec import EXTRACT,ANALYSIS,WORK,tex_hash

def probe(path):
    s=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=codec_name,width,height,avg_frame_rate,nb_read_packets,pix_fmt','-count_packets','-of','json',str(path)]))['streams'][0]
    if (s['codec_name'],s['width'],s['height'],s['pix_fmt']) not in [('mobiclip',400,h,'yuv420p') for h in (240,480)]:
        raise ValueError(f'Format inconnu {s}')
    s['frames']=int(s.pop('nb_read_packets'))
    num,den=map(int,s['avg_frame_rate'].split('/'))
    s['seconds']=s['frames']*den/num
    return s
def frames(path,info,pix='yuv420p'):
    stride=info['width']*info['height']*(3 if pix=='rgb24' else 3)/ (1 if pix=='rgb24' else 2)
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:v:0','-an','-fps_mode','passthrough',
        '-pix_fmt',pix,'-c:v','rawvideo','-threads','1','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=2**20) as p:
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
def scan():
    summary={}
    for path in sorted((EXTRACT/'mov').glob('*.moflex')):
        info=probe(path)
        keys=set()
        dest=ANALYSIS/(path.stem+'.frames')
        with dest.open('w') as f:
            for i,data in enumerate(frames(path,info)):
                values=[' '.join(map(tex_hash,triple)) for triple in split(data,info['height'])]
                keys.add(values[0])
                f.write(' '.join(values)+'\n')
        info['unique']=len(keys)
        summary[path.stem]=info
        print(path.stem,info,flush=True)
    (ANALYSIS/'mobiclip.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__': scan()
