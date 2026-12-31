from place import *
# QA only: temporary start near the original clerk, with the original interaction intact.
k=sys.argv[1]
x,z={'t101i27':(-9.5,-19),'t101i29':(-37,-17),'t401i21':(30.6,-111.8),'t401i23':(-52,-31)}[k]
if len(sys.argv)>3:x,z=map(float,sys.argv[3:5])
s='t102g00'; dest=Path(sys.argv[2])
def emit(name,data):
 path=dest/name;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(xp(data))
path='data/map/'+s+'/mapenv.pck'
ps='PS_t102g00_'+k
e=unpack(g(path))
e[s+'_funcpt.bin']=e[s+'_funcpt.bin'].replace(b'PS_t102g00_t101g00',ps.encode()).replace(b'\x00t101g00\x00',b'\x00'+k.encode()+b'\x00')
emit(path,e)
for m in [s,k]:
 u=pack(g,m);d=bytearray(u[m+'_layout.bin'])
 for kind,v,p in cfgrows(d):
  if m==s and v and v[0]==crc('MJ_t102g00_t101g00'):
   struct.pack_into('<4fI3f',d,p+12,639,-24,-27,0,4,50,45,7);break
  if m==k and kind==0xea0be3a5:
   struct.pack_into('<I4f',d,p+8,crc(ps),x,0,z+21,3.141593);break
 else:raise ValueError(m)
 u[m+'_layout.bin']=bytes(d)
 emit(f'data/res/map/{m}/{m}.pck',u)

