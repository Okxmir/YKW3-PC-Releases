"""Images Mobiclip x4. The clock, presentation order and audio remain the game's. An image is found by its three YUV planes. Two 400x240 images for double generics."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,features
import numpy as np
from collections import deque
import struct,json,os,time,zlib,io,shutil,argparse
from movies import ANALYSIS,EXTRACT,frames
from codec import ROOT
PACK=ROOT/'YoKaiWatch3'/'HD'
HEADER=struct.Struct('<8sII')
ENTRY=struct.Struct('<QQQQIIII')
MAGIC=b'YWHDFM02'
def jpeg(rgb,quality):
    f=io.BytesIO()
    Image.fromarray(rgb).save(f,format='JPEG',quality=quality,subsampling=0,optimize=False,progressive=False)
    body=f.getvalue()
    return body,zlib.crc32(body)

def build(name,info,net,args):
    dest=Path(args.sortie).resolve()
    dest.mkdir(exist_ok=True,parents=True)
    file=dest/(name+'.yhv')
    if file.exists():
        with file.open('rb') as f: magic,n,sz=HEADER.unpack(f.read(HEADER.size))
        if magic!=MAGIC or sz!=ENTRY.size or not n: raise ValueError(f'Archive existante différente {file}')
        print(name,n,'déjà présent',flush=True)
        return
    if shutil.disk_usage(dest).free < 25*2**30: raise OSError('Volume free margin less than 25 Gio')
    d=ANALYSIS/'traitements'/dest.name
    d.mkdir(exist_ok=True,parents=True)
    file_tmp=file.with_name(file.name+f'.{os.getpid()}.part')
    t0=time.monotonic()
    keys=[list(map(lambda v:int(v,16),l.split())) for l in (ANALYSIS/(name+'.frames')).read_text().splitlines()]
    source=EXTRACT/'mov'/(name+'.moflex')
    h=info['height']
    if len(keys)!=info['frames'] or h not in [240,480]:raise ValueError(name)
    ordered={}
    for i,line in enumerate(keys):
        if len(line)!=(3 if h==240 else 9):raise ValueError(i)
        for part in range(h//240):
            j=0 if h==240 else 3+part*3
            k=tuple(line[j:j+3])
            ordered.setdefault(k,(i,part))
    plan={v:k for k,v in ordered.items()}
    todo=[];pending=deque();records=[]
    with file_tmp.open('xb') as f,ThreadPoolExecutor(max_workers=args.cpu) as pool:
        def drain():
            k,i,part,job=pending.popleft()
            body,crc=job.result()
            records.append(ENTRY.pack(*k,f.tell(),len(body),i,part,crc))
            f.write(body)
            if len(records)%500==0:
                dt=time.monotonic()-t0
                print(name,len(records),'/',len(ordered),round(f.tell()/2**20,1),'Mio',round(len(records)/dt,1),'images/s',flush=True)
                if shutil.disk_usage(dest).free < 24*2**30:raise OSError('Margin of reached volume')
        def submit():
            if not todo:return
            rgb=net.video([v[3] for v in todo],args.force)
            if rgb.shape!=(len(todo),960,1600,3):raise ValueError('Video output dimensions')
            for n,(k,i,p,_) in enumerate(todo):
                pending.append((k,i,p,pool.submit(jpeg,rgb[n],args.qualite)))
                if len(pending)>args.cpu*2:drain()
            todo.clear()
        f.write(HEADER.pack(MAGIC,len(ordered),ENTRY.size))
        f.write(bytes(len(ordered)*ENTRY.size))
        for i,b in enumerate(frames(source,info,'rgb24')):
            orig=np.frombuffer(b,dtype=np.uint8).reshape((h,400,3))
            for part in range(h//240):
                k=plan.get((i,part))
                if k is None:continue
                todo.append((k,i,part,orig[part*240:part*240+240]))
                if len(todo)>=args.batch:submit()
        submit()
        while pending:drain()
        if len(records)!=len(ordered):raise ValueError('Nombre d’images')
        octets=f.tell()
        f.seek(HEADER.size)
        f.write(b''.join(records))
        f.flush();os.fsync(f.fileno())
    file_tmp.rename(file)
    stats=dict(segments=info['frames']*(h//240),distincts=len(records),qualite=args.qualite,force=args.force,
               sortie=[1600,960],octets=octets,secondes=round(time.monotonic()-t0,2))
    print(name,'terminé',stats,flush=True)
    (d/(name+'.json')).write_text(json.dumps(stats,indent=2))
def main():
    from ai import Anime
    info=json.loads((ANALYSIS/'mobiclip.json').read_text())
    p=argparse.ArgumentParser()
    p.add_argument('--films',nargs='+',choices=list(info))
    p.add_argument('--sortie',default=PACK)
    p.add_argument('--qualite',type=int,default=95,choices=range(85,101))
    p.add_argument('--force',type=float,default=.85)
    p.add_argument('--cpu',type=int,default=4,choices=range(1,13))
    p.add_argument('--batch',type=int,default=4,choices=range(1,9))
    args=p.parse_args()
    if not 0<=args.force<=1:raise ValueError('Intensity')
    if not features.check_feature('libjpeg_turbo'):print('Pillow without libjpeg-turbo, slower encoding.')
    net=Anime()
    for name in args.films or sorted(info,key=lambda name:(info[name]['height'],'evop' not in name and 'evlg' not in name,info[name]['frames'])):
        build(name,info[name],net,args)
if __name__=='__main__':main()
