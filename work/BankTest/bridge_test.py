from counter import *
# Only used on disposable test profiles. Exercise the counter opcodes on a reachable field event.
for k in a:
 if not k.startswith('seq/prog_common_'):continue
 x=raw(k);q=seq(x)
 if 'RunWarpMirror' not in q:continue
 f,l,c,v,s=map(bytearray,parts(x))
 for row in struct.iter_unpack('<II6HI',f):
  if sstr(s,row[0])!='RunWarpMirror':continue
  p=row[2]
  j,h=next((i,h) for i,(_,h,n) in enumerate(struct.iter_unpack('<III',l))if p<=n<row[3])
  struct.pack_into('<I',l,j*12+8,p)
  for no,(op,args,dst) in enumerate([(10,[],1001),(15116,[(1,0x424e4b31),(1,0)],1001),(30,[(2,h),(4,1001)],1002),(11,[(1,0)],1001)]):
   struct.pack_into('<4HI',c,(p+no)*12,len(v)//8,len(args),dst,op,0)
   for typ,y in args:v.extend(struct.pack('<II',typ,y))
 out=bytearray(x[:32]);struct.pack_into('<H',out,18,len(v)//8)
 for i,b in zip((6,8,12,16,22),(f,l,c,v,s)):
  struct.pack_into('<H',out,i,len(out)//4);out+=struct.pack('<I',len(b)*8)+b+b'\0'*(-len(b)%4)
 path=Path('TestXQ')/k;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(out)

