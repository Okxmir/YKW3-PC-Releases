exec(open('counter.py').read().split('def mod')[0])
def patch(x,name):
 f,l,c,v,s=map(bytearray,parts(x))
 for i,r in enumerate(struct.iter_unpack('<II6HI',f)):
  if sstr(s,r[0])!=name:continue
  start,stop=r[2:4]
  pc=start
  def op(code,*args,d=1001):
   nonlocal pc
   assert pc<stop
   struct.pack_into('<4HI',c,pc*12,len(v)//8,len(args),d,code,0)
   pc+=1
   for a in args:
    if isinstance(a,str):
     t,y=24,len(s);s.extend(a.encode('utf8')+b'\0')
    elif type(a)==int:t,y=1,a
    else:t,y=a
    v.extend(struct.pack('<II',t,y&0xffffffff))
  R=lambda x:(4,x)
  H=lambda x:(2,x)
  op(530,4,d=2000)
  for j,txt in enumerate(['Fruit défendu   × 1','Pièce rouge   × 143','Page suivante','Retour']):op(100,txt,j,d=2000)
  op(20,H(0x9873a9d7),0,0,(3,1084227584),(3,1084227584),3,R(2000),4,d=2001)
  op(11,0,d=1000)
  break
 else:raise ValueError(name)
 out=bytearray(x[:32]);struct.pack_into('<H',out,18,len(v)//8)
 for i,b in zip((6,8,12,16,22),(f,l,c,v,s)):
  struct.pack_into('<H',out,i,len(out)//4);out+=struct.pack('<I',len(b)*8)+b+b'\0'*(-len(b)%4)
 assert list(map(bytes,(f,l,c,v,s)))==parts(bytes(out))
 return out
for k in a:
 if k.startswith('seq/menu/MainMenu_') and 'MainMenu' in seq(raw(k)):
  path=Path('NatifData/00040000001d6900/romfs')/k;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(patch(raw(k),'MainMenu'))
