"""Resolve lab-only crash logs using the local game's public function table."""
import ctypes as c,sys,re,bisect
from pathlib import Path
test=sys.argv[1]
log=(Path(__file__).parent/'Trials'/test/'jeu.log').read_text('utf8',errors='replace')
offsets=re.findall(r'yw3_eur_([a-z]+).dll\+([0-9a-f]+)',log)
assert offsets
f=Path('D:/YoKaiWatch3-1080p/Verifications/Dungeons/Limbes-lab/ModuleFactory/Data/modules')/('yw3_eur_'+offsets[0][0]+'.dll')
lib=c.CDLL(str(f))
u=c.c_uint64
lib.clockwork_module.restype=c.POINTER(u)
p=lib.clockwork_module((u*7)(1))
assert p[0]==1 and 20000<p[2]<1000000
table=(u*(p[2]*2)).from_address(p[1])
func=sorted((table[2*i+1]-lib._handle,table[2*i]&0xffffffff) for i in range(p[2]))
for lang,offset in offsets:
 n=int(offset,16);f,src=func[bisect.bisect_right(func,(n,1<<32))-1]
 print('%s %08x +%x'%(lang,src,n-f))
