"""Creates HD surfaces from the game decoder when its pixels differ. The main catalog remains the reference for out-of-play tools. A YVC file contains only observed variants, indexed by the three original planes. No audio streams and no additional clocks."""
import io,subprocess,zlib
import numpy as np
from PIL import Image,JpegImagePlugin
from cutscenes import HEADER,ENTRY,jpeg
from deliver import DIST,ecrire,digest

MAGIC=b'YWHDVC02'

def color(data):
    # Match the YUV420 to RGB conversion used in the original FFmpeg pass.
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','yuv420p',
         '-s','400x240','-i','pipe:0','-an','-fps_mode','passthrough',
         '-pix_fmt','rgb24','-c:v','rawvideo','-threads','1','-f','rawvideo','pipe:1']
    buf=subprocess.run(cmd,input=b''.join(data),stdout=subprocess.PIPE,check=True).stdout
    return np.frombuffer(buf,np.uint8).reshape((len(data),240,400,3))

def verifier(archive,items,hashes):
    with archive.open('rb') as f:
        header=HEADER.unpack(f.read(HEADER.size))
        if header!=(MAGIC,len(items),ENTRY.size):raise ValueError('Version header')
        rows=[ENTRY.unpack(f.read(ENTRY.size)) for _ in items]
        for (src,(frame,part,_)),record,expected in zip(items.items(),rows,hashes,strict=True):
            y,u,v,offset,n,i,j,crc=record
            if (y,u,v)!=src or offset!=f.tell() or (i,j)!=(frame,part):raise ValueError('Position or key of variant')
            data=f.read(n)
            if not n or len(data)!=n or zlib.crc32(data)!=crc or expected!=crc:raise ValueError('CRC de la variante')
            with Image.open(io.BytesIO(data)) as img:
                if img.format!='JPEG' or img.size!=(1600,960) or img.mode!='RGB' or JpegImagePlugin.get_sampling(img)!=0:
                    raise ValueError('Format de la variante')
                img.load()
        if f.read(1):raise ValueError('End of file')
    return dict(nom=archive.name,octets=archive.stat().st_size,sha256=digest(archive),images=len(items),
                dimensions=[1600,960],qualite=95,force=.85)

def produire(name,sources,net,dest):
    archive=dest/(name+'.yvc')
    out=io.BytesIO()
    out.write(HEADER.pack(MAGIC,len(sources),ENTRY.size))
    out.write(bytes(len(sources)*ENTRY.size))
    rows=[];crcs=[]
    keys=list(sources)
    for begin in range(0,len(keys),16):
        group=keys[begin:begin+16]
        rgb=color([b''.join(sources[k][2]) for k in group])
        for a in range(0,len(group),4):
            chunk=group[a:a+4]
            hd=net.video(list(rgb[a:a+len(chunk)]),.85)
            if hd.shape!=(len(chunk),960,1600,3):raise ValueError('Different video factor')
            for key,im in zip(chunk,hd,strict=True):
                i,part,_=sources[key]
                body,crc=jpeg(im,95)
                rows.append(ENTRY.pack(*key,out.tell(),len(body),i,part,crc))
                crcs.append(crc)
                out.write(body)
    out.seek(HEADER.size)
    out.write(b''.join(rows))
    ecrire(archive,out.getvalue())
    return verifier(archive,sources,crcs)
