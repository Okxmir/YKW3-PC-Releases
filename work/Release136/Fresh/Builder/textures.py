"""Produces RGBA8 Zstd streams by category. Verifies geometry, meaning and alpha. Relaunches possible by category, without touching either the ROM or archives already finalized."""
from pathlib import Path

import argparse, csv, json, os, struct, time, collections, threading, shutil, hashlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
import zstandard as zstd
from unpack import WORK,RAW,ANALYSIS,open_image,load_index
from codec import ROOT,tex_hash,dll

PACK=ROOT/'YoKaiWatch3'/'HD'
HEADER=struct.Struct('<8sII')
ENTRY=struct.Struct('<QHHHHQII')
MAGIC=b'YWHDTX02'
LOCAL=threading.local()
ORDER='libelles interface personnages portraits yokai medailles objets illustrations evenements accessoires effets polices autres decors'.split()
def choose(r):
    w,h,fmt,cat=r['w'],r['h'],r['fmt'],r['cat']
    scale=4 if max(w,h)<=512 and (cat!='decors' or w*h<=65536) else 2
    if cat=='polices': return (4,0.,'polices')
    if fmt in (5,6,7,8,9,10,11):return (scale,0.,'canaux')
    if cat=='effets':return (scale,.36 if fmt in (0,4,12,13) else .0,'effets')
    if cat=='libelles':return (scale,.58,'libelles')
    if cat in ('interface','objets'):return (scale,.72,'interface')
    if cat=='decors':return (scale,.83,'decors')
    return (scale,.87,'art')

def candidates():
    result={}
    with (ANALYSIS/'candidats.tsv').open(encoding='ascii') as f:
        for i,(r,line) in enumerate(zip(load_index(),f,strict=True)):
            j,t,y,*rest=line.rstrip().split('\t')
            if int(j)!=i or y!=r['hash']: raise ValueError(f'Index désynchronisé {i}')
            # The vertical-first 8x8 Morton arrangement of Level-5 tiling becomes transposed on the GPU.
            w,h=r['w'],r['h']
            W,H=1<<(w-1).bit_length(),1<<(h-1).bit_length()
            if (w,h)!=(W,H):
                # Rotated, padded to the PICA surface. Both glyph atlases verified byte for byte with F10.
                with RAW.open('rb') as binary:
                    binary.seek(r['offset'])
                    tiles=np.frombuffer(binary.read(r['size']),np.uint8).reshape((h//8,w//8,-1)).transpose(1,0,2)
                    padded=np.zeros((W//8,H//8,tiles.shape[2]),np.uint8)
                    padded[:w//8,:h//8]=tiles
                    t=tex_hash(padded.tobytes())
            key=(int(t,16),H,W,r['fmt'])
            if key in result: raise ValueError(f'Identifiant ambigu {i} {key}')
            r['gpu']=t
            result[key]=r
    return result

def compress(key,factor,pixels):
    if not hasattr(LOCAL,'enc'):
        LOCAL.enc=zstd.ZstdCompressor(level=2,write_checksum=True)
    if (pixels.dtype==np.uint8 and pixels.shape==(key[1]*factor,key[2]*factor,4)
        and pixels.flags.c_contiguous):
        delta=np.empty(pixels.size,dtype=np.uint8)
        if dll.planar_delta(pixels.ctypes.data,pixels.shape[1],pixels.shape[0],delta.ctypes.data):
            return LOCAL.enc.compress(delta),2
    # Non-contiguous inputs and images requiring padding keep interleaved rows.
    if pixels.dtype==np.uint8 and pixels.shape[-1]==4 and pixels.strides[-1]==1:
        hh,ww=pixels.shape[:2]
        pixels=pixels.view(np.uint32).reshape(hh,ww).T.copy().view(np.uint8).reshape(ww,hh,4)
    else:
        pixels=np.ascontiguousarray(pixels.transpose(1,0,2))
    h,w,_=pixels.shape
    if w>key[1]*factor or h>key[2]*factor: raise ValueError('Sens ou dimensions incorrectes')
    if w!=key[1]*factor or h!=key[2]*factor:
        pad=np.zeros((key[2]*factor,key[1]*factor,4),np.uint8)
        pad[:h,:w]=pixels
        pixels=pad
    delta=np.empty_like(pixels)
    delta[0]=pixels[0]
    np.subtract(pixels[1:],pixels[:-1],out=delta[1:])
    return LOCAL.enc.compress(memoryview(delta).cast('B')),1

