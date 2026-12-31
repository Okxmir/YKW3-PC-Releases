"""Index of the five official editions. No user filename is assumed."""
from pathlib import Path
import csv, hashlib, json, os, re, struct, time
from collections import Counter
import numpy as np
from codec import ROOT,WORK,tex_hash
import unpack
import textures as tx


def carte(lg):
    if lg!=os.environ['Y3_LANGUAGE']:raise ValueError('Wrong cartridge '+lg)
    return WORK
def brut(r):return r['hash'],r['w'],r['h'],r['fmt']
def cle(r):return int(r['gpu'],16),1<<(r['h']-1).bit_length(),1<<(r['w']-1).bit_length(),r['fmt']
def onglet(lg):
    base=carte(lg)
    with (base/'Index/textures.tsv').open(encoding='utf8') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            for k in ('w','h','fmt','offset','size','copies','level'):r[k]=int(r[k])
            yield r

def orienter(f,r):
    f.seek(r['offset'])
    raw=f.read(r['size'])
    if tex_hash(raw)!=r['hash']:raise OSError(r['name'])
    w,h=r['w'],r['h']
    W,H=1<<(w-1).bit_length(),1<<(h-1).bit_length()
    data=np.frombuffer(raw,'u1').reshape(h//8,w//8,-1).transpose(1,0,2)
    if (w,h)!=(W,H):
        padded=np.zeros((W//8,H//8,data.shape[2]),np.uint8)
        padded[:w//8,:h//8]=data
        data=padded
    return tex_hash(data.tobytes())

