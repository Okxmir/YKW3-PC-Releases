"""Gateway to the same PICA decoder and the same identifier as Clockwork."""
import ctypes as C
from pathlib import Path
import struct
import sys

import os
ROOT=Path(__file__).resolve().parents[1]
WORK=Path(os.environ['Y3_WORK'])
BUILD=Path(__file__).resolve().parent
EXTRACT=WORK/'Source'/'romfs'
ANALYSIS=WORK/'Index'

dll = C.CDLL(str(BUILD/'codec.dll'))
P = C.c_void_p
N = C.c_size_t
U = C.c_uint32
CALLBACK = C.CFUNCTYPE(None, C.c_char_p, C.c_uint64, C.c_uint64)
dll.list_archive.argtypes = [P,N,CALLBACK]
dll.expand_l5.argtypes = [P,N,P,N]
dll.gpu_hash.argtypes = [P,N]
dll.gpu_hash.restype = C.c_uint64
dll.rgba8.argtypes = [P,N,U,U,U,P]
dll.planar_delta.argtypes = [P,C.c_int,C.c_int,P]
dll.monochrome.argtypes = [P,N]
def arc_index(data):
    entries = []
    @CALLBACK
    def add(name,offset,length):
        entries.append((name.decode('cp932',errors='replace'),offset,length))
    addr = C.addressof(C.c_char.from_buffer(data))
    if dll.list_archive(addr,len(data),add) != len(entries):
        raise ValueError('Table ARC0 invalide')
    return entries

def expand(raw):
    size = struct.unpack_from('<I',raw)[0]>>3
    if size > 128*1024*1024:
        raise ValueError(f'Taille L5 {size}')
    buf = C.create_string_buffer(size)
    if not dll.expand_l5(raw,len(raw),buf,size):
        raise ValueError(f'Compression L5 {raw[:4].hex()} ({len(raw)} octets)')
    return buf.raw

def tex_hash(raw):
    return f'{dll.gpu_hash(raw,len(raw)):016x}'

def decode(raw,w,h,fmt):
    from PIL import Image
    if not (8<=w<=4096 and 8<=h<=4096):
        raise ValueError('Taille texture')
    buf = C.create_string_buffer(w*h*4)
    if not dll.rgba8(raw,len(raw),w,h,fmt,buf):
        raise ValueError('Format ou longueur de texture invalide')
    return Image.frombytes('RGBA',(w,h),buf.raw,'raw','RGBA',0,-1)
