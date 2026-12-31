"""Produces font, pictogram and sign editing without changing the basic packs."""
import argparse, csv, io, json, os, struct, zlib
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
from PIL import Image,ImageDraw
import zstandard as zstd
from sheets import police,entries,body,pixels as load_pixels
from textures import PACK,ORDER,WORK


FILE='Enseignes.yhp'
MAGIC=b'YWHDSG01'
HEADER=struct.Struct('<8sII')
ROW=struct.Struct('<Q8HII')
LIMIT=64*1024**2

def load_patch(path):
    if not path.exists():return {}
    if path.stat().st_size>16*1024**2:raise ValueError(FILE)
    content=path.read_bytes()
    signature,n,stride=HEADER.unpack_from(content)
    if signature!=MAGIC or not 1<=n<=4096 or stride!=ROW.size:raise ValueError(FILE)
    payload=content[HEADER.size:]
    if not ROW.size*n<=zstd.frame_content_size(payload)<=LIMIT or not zstd.get_frame_parameters(payload).has_checksum:
        raise ValueError(FILE)
    data=zstd.ZstdDecompressor().decompress(payload,max_output_size=LIMIT,allow_extra_data=False)
    pos=0
    table=defaultdict(list)
    for i in range(n):
        *key,x,y,w,h,crc_in,crc_out=ROW.unpack_from(data,pos)
        pos+=stride
        _,tw,th,fmt,k=key
        if not (1<=tw<=1024 and 1<=th<=1024 and fmt<14 and k in (2,4) and w and h and x+w<=th*k and y+h<=tw*k):
            raise ValueError((key,x,y,w,h))
        end=pos+w*h*4
        if end>len(data) or zlib.crc32(data[pos:end])!=crc_out:raise ValueError(key)
        patches=table[tuple(key)]
        if any(x<xx+len(part) and xx<x+w and y<yy+part.shape[1] and yy<y+h for xx,yy,_,part in patches):
            raise ValueError((key,'superposition'))
        patches.append((x,y,crc_in,np.frombuffer(data,np.uint8,w*h*4,pos).reshape((w,h,4))))
        pos=end
    if pos!=len(data):raise ValueError('Fin de fichier')
    return dict(table)

def apply_patch(pixels,parts):
    for x,y,crc,section in parts:
        w,h,_=section.shape
        area=pixels[x:x+w,y:y+h]
        if zlib.crc32(area.tobytes())!=crc:raise ValueError((x,y,'base différente'))
        area[:]=section

