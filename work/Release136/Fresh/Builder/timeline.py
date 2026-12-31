"""Chronology and average luminance per pavement, for the small differences of the two Mobiclip decoders."""
from streams import ANALYSIS,EXTRACT,frames,split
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
    index=ANALYSIS/(name+'.frames')
    if file.exists():
        if file.stat().st_size!=HEADER.size+ROW.size*info['frames']*(info['height']//240):raise ValueError(file)
        if index.exists():return
    temp=file.with_suffix('.yht.partial')
    table=index.with_suffix('.frames.partial')
    keys=index.read_text('ascii').splitlines() if index.exists() else None
    h=info['height']
    if keys is not None and len(keys)!=info['frames']:raise ValueError(index)
    with temp.open('wb') as f,table.open('w',encoding='ascii') as out:
        f.write(HEADER.pack(MAGIC,info['frames'],h//240))
        for i,b in enumerate(frames(EXTRACT/'mov'/(name+'.moflex'),info)):
            parts=list(split(b,h))
            ids=[[tex_hash(x) for x in t] for t in parts]
            line=' '.join(' '.join(t) for t in ids)
            if keys is not None and keys[i]!=line:raise IOError(f'{name} {i}')
            out.write(line+'\n')
            for j in range(1 if h==480 else 0,len(parts)):
                f.write(ROW.pack(*[int(x,16) for x in ids[j]],mean(parts[j][0])))
    # Both files come from the same decode. Validate before publication.
    import hashlib
    catalog=json.loads((Path(__file__).parent/'catalog.json').read_text('ascii'))
    key='Languages/'+dest.name+'/'+file.name if '0103' in name else 'Common/'+file.name
    if hashlib.sha256(temp.read_bytes()).hexdigest()!=catalog[key][1]:raise ValueError('Incorrect movie index '+name)
    table.replace(index)
    temp.replace(file)
    print(name,info['frames'],h//240,flush=True)
