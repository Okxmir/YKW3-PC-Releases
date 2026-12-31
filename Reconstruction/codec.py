"""Gateway to the same PICA decoder and the same identifier as Clockwork."""
import ctypes as C
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'work'
EXTRACT = WORK / 'extrait' / 'romfs'
BUILD = WORK / 'build'
SRC = WORK / 'sources' / 'clockwork' / 'runtime' / 'src'
ANALYSIS = WORK / 'analyses'
def prepare():
    tex = (SRC / 'video/texture.cpp').read_text(encoding='utf-8')
    gpu = (SRC / 'video/gpu/gpu.cpp').read_text(encoding='utf-8')
    begin = gpu.index('uint64_t hash_bytes(const uint8_t *p, size_t n) {')
    code = (tex[:tex.index('// wrap modes')] + '\n}\n' +
            tex[tex.index('void decode_texture('):tex.index('Rgba sample_texture(')] +
            '\n}\n' + gpu[begin:gpu.index('SDL_GPUSampler *sampler(',begin)])
    BUILD.mkdir(parents=True,exist_ok=True)
    (BUILD / 'decoder.inc').write_text(code,encoding='utf-8')
if __name__ == '__main__' and '--prepare' in sys.argv:
    prepare()
    sys.exit(0)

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
def arc_index(data):
    entries = []
    @CALLBACK
    def add(name,offset,length):
        entries.append((name.decode('cp932',errors='replace'),offset,length))
    addr = C.addressof(C.c_char.from_buffer(data))
    if dll.list_archive(addr,len(data),add) != len(entries):
        raise ValueError('Table ARC0 invalid')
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
        raise ValueError('Size texture')
    buf = C.create_string_buffer(w*h*4)
    if not dll.rgba8(raw,len(raw),w,h,fmt,buf):
        raise ValueError('Invalid texture size or length')
    return Image.frombytes('RGBA',(w,h),buf.raw,'raw','RGBA',0,-1)
