"""Chronology and average luminance per pavement, for the small differences of the two Mobiclip decoders."""
from movies import ANALYSIS,EXTRACT,frames,split
from codec import ROOT,tex_hash
import numpy as np
from pathlib import Path
import struct,json,os,argparse
HEADER=struct.Struct('<8sII')
ROW=struct.Struct('<QQQ192s')
MAGIC=b'YWHDTM02'
PACK=ROOT/'YoKaiWatch3'/'HD'
def mean(y):
    blocks=np.frombuffer(y,'u1').reshape(12,20,16,25)
    return ((blocks.sum((1,3),dtype='u4')+250)//500).astype('u1').tobytes()
def build(name,info,dest):
    dest.mkdir(exist_ok=True,parents=True)
    file=dest/(name+'.yht')
    if file.exists():
        if file.stat().st_size!=HEADER.size+ROW.size*info['frames']*(info['height']//240):raise ValueError(file)
        return
    temp=file.with_name(file.name+f'.{os.getpid()}.part')
    keys=(ANALYSIS/(name+'.frames')).read_text().splitlines()
    h=info['height']
    with temp.open('xb') as f:
        f.write(HEADER.pack(MAGIC,info['frames'],h//240))
        for i,b in enumerate(frames(EXTRACT/'mov'/(name+'.moflex'),info)):
            parts=list(split(b,h))
            if keys[i]!=' '.join(' '.join(tex_hash(x) for x in t) for t in parts): raise IOError(f'{name} {i}')
            for t in parts[(1 if h==480 else 0):]:
                f.write(ROW.pack(*[int(tex_hash(x),16) for x in t],mean(t[0])))
    temp.rename(file)
    print(name,info['frames'],h//240,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sortie',type=Path,default=PACK)
    args=p.parse_args()
    for name,info in json.loads((ANALYSIS/'mobiclip.json').read_text()).items():
        build(name,info,args.sortie)
