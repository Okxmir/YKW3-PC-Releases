"""Refresh just the 25 Yo-kai Pad records in the current edition's graphics archive."""
from pathlib import Path
import csv,hashlib,os,struct,subprocess,tempfile,zlib
import zstandard as zstd

ROOT=Path(__file__).resolve().parents[1]
HEADER=struct.Struct('<8sII')
ROW=struct.Struct('<Q8HII')
ATLAS=0x45beca816b589dd8
LIMIT=64*1024**2
def compile_filter():
    files=sorted(Path(__file__).with_name('PadFilter').glob('*.cs'))
    if len(files)!=5:raise ValueError('Missing Pad renderer sources')
    version=hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()[:16]
    build=ROOT/'work'/'build'
    exe=build/f'Pad-{version}.exe'
    if exe.exists():return exe
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory(dir=build) as temp:
        target=Path(temp)/exe.name
        subprocess.run([csc,'/nologo','/target:exe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(target),*files],check=True)
        try:target.rename(exe)
        except FileExistsError:pass
    return exe

def render(work,language):
    with (work/'analyses/textures.tsv').open('r',encoding='utf8') as src:
        row,=[r for r in csv.DictReader(src,delimiter='\t') if r['level']=='0' and
              r['name']==f'data/menu/mm_top_d00_{language}.xa/002.xi' and r['archive']==f'yw_lg_{language}.fa']
    if (row['w'],row['h'],row['fmt'],row['size'])!=('512','256','4','262144'):raise ValueError('Unexpected Pad layout')
    with tempfile.TemporaryDirectory(dir=work,prefix='Pad-') as stage:
        out=Path(stage)/'icons.bin'
        subprocess.run([compile_filter(),'--pad-icons',work/'tuiles.bin',row['offset'],out],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        raw=out.read_bytes()
    if struct.unpack_from('<I',raw)[0]!=25:raise ValueError('Complete Pad output')
    items={}
    pos=4
    for i in range(25):
        cell=struct.unpack_from('<4I',raw,pos)
        expected=(224*(i%8),224*(i//8),224,224) if i<23 else (1792+128*(i-23),896,128,128)
        if cell!=expected:raise ValueError('Incorrect Pad region')
        pos+=16
        end=pos+cell[2]*cell[3]*4
        items[cell]=raw[pos:end]
        pos=end
    if len(raw)!=pos:raise ValueError('Truncated Pad output')
    return items

def convert(source,items):
    signature,count,size=HEADER.unpack_from(source)
    if signature!=b'YWHDSG01' or size!=ROW.size or not 1<=count<=4096:raise ValueError('Bad graphics archive')
    compressed=source[HEADER.size:]
    if not 0<zstd.frame_content_size(compressed)<=LIMIT:raise ValueError('Graphics archive size')
    data=bytearray(zstd.ZstdDecompressor().decompress(compressed,allow_extra_data=False))
    seen=set()
    pos=0
    for i in range(count):
        fields=ROW.unpack_from(data,pos)
        code,tw,th,fmt,k,x,y,w,h,crc_in,crc_out=fields
        at=pos+ROW.size
        end=at+4*w*h
        if end>len(data) or zlib.crc32(data[at:end])!=crc_out:raise ValueError('Incorrect graphics record')
        if code==ATLAS:
            cell=x,y,w,h
            if (tw,th,fmt,k)!=(256,512,4,4) or cell in seen or cell not in items:raise ValueError(('Incorrect Pad atlas',fields))
            seen.add(cell)
            payload=items[cell]
            if len(payload)!=end-at:raise ValueError('Icon byte count')
            data[at:end]=payload
            ROW.pack_into(data,pos,*fields[:-1],zlib.crc32(payload))
        pos=end
    if pos!=len(data) or seen!=items.keys() or len(seen)!=25:raise ValueError('Missing Pad regions')
    result=source[:HEADER.size]+zstd.ZstdCompressor(level=12,write_checksum=True).compress(data)
    if zstd.ZstdDecompressor().decompress(result[HEADER.size:])!=data:raise ValueError('Graphics pack verification failed')
    return result


