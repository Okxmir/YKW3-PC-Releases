"""Checks the name cells and signs of local and general maps. A new workshop can also apply the same pass to already produced packs."""
import argparse,json,os
from pathlib import Path
import numpy as np
from PIL import Image
import zstandard as zstd
from places import Lieux
from textures import PACK,RAW,ORDER,HEADER,ENTRY,MAGIC,compress,candidates


def entries(f):
    magic,n,stride=HEADER.unpack(f.read(HEADER.size))
    if magic!=MAGIC or stride!=ENTRY.size or not 1<=n<=28334:raise ValueError(f.name)
    rows=[ENTRY.unpack(f.read(stride)) for _ in range(n)]
    pos=f.tell()
    for code,w,h,fmt,factor,a,b,c in rows:
        if c not in (1,2) or pos!=a or factor not in (2,4) or b>96*2**20:raise ValueError(hex(code))
        pos+=b
    if pos!=os.fstat(f.fileno()).st_size:raise ValueError(f.name)
    return rows

def body(f,r):
    f.seek(r[5])
    return f.read(r[6])

def pixels(f,r):
    code,w,h,fmt,k,*_=r
    if k not in (2,4) or not 0<w<=1024 or not 0<h<=1024 or r[7] not in (1,2):raise ValueError(hex(code))
    b=body(f,r)
    if zstd.frame_content_size(b)!=w*h*k*k*4 or not zstd.get_frame_parameters(b).has_checksum:
        raise ValueError(f.name)
    arr=np.frombuffer(zstd.ZstdDecompressor().decompress(b,allow_extra_data=False),np.uint8)
    if r[7]==2:arr=arr.reshape(4,-1).T
    return np.cumsum(arr.reshape(h*k,w*k,4),axis=0,dtype=np.uint8)

def read(f,r):
    return pixels(f,r).transpose(1,0,2).copy()

def police(pack):
    with (pack/'Fonts.yhd').open('rb') as f:
        row=next(r for r in entries(f) if r[0]==0xea9784a49cce8039)
        return Lieux(Image.fromarray(read(f,row)))

