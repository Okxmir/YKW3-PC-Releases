import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'Dungeons'))
from import_zone import *
k=sys.argv[5]
out=Path(__file__).resolve().parent/sys.argv[4]/'romfs'
out.mkdir(parents=True,exist_ok=False)
e=gate_test(); path='data/map/t102g00/mapenv.pck'
u=unpack(g(path))
u['t102g00_funcpt.bin']=u['t102g00_funcpt.bin'].replace(b'PS_t102g00_t101g00',('PS_t102g00_'+k).encode()).replace(b'\x00t101g00\x00',b'\0'+k.encode()+b'\0')
e[path]=xp(u)
m=pack(g,k);d=bytearray(m[k+'_layout.bin'])
t,v,p=list(cfgrows(d))[1]
assert len(v)==5
struct.pack_into('<I4f',d,p+8,crc('PS_t102g00_'+k),*map(float,sys.argv[6:10]))
m[k+'_layout.bin']=bytes(d)
e[f'data/res/map/{k}/{k}.pck']=xp(m)
archive(out,e)
