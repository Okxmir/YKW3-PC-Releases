"""Translate the scripted Potofeu sequence from the player's second cartridge.

Its event language used 2110 (subcommand, ...). The newer interpreter uses
individual operations instead. Never transcode the Japanese motion keys.
"""
from events import *
def scene_assets(src):
 # Some item IDs refer to entirely different models in YKW3. Resolve
 # every cut-local asset before packing the program, in a private path.
 for rawname in xparts(src)[-1].split(b'\0'):
  if not rawname.startswith(b'data/'):continue
  name=rawname.decode('ascii')
  part,base=name.rsplit('/',1)
  path=part+'/i'+base[1:] if name in b else name
  assert len(path)==len(name) and path not in b
  yield name,path
def stage_cut(src,num):
 funcs,labels,code,vs,s=xparts(src)
 assert len(funcs)==24 and len(labels)==12
 s=s.replace(('ev11_%04d_010'%num).encode(),('ev86_%04d_010'%num).encode())
 for a0,b0 in scene_assets(src):s=s.replace(a0.encode(),b0.encode())
 entries=list(struct.iter_unpack('<II',vs))
 buf=bytearray();args=bytearray()
 def number(j):return(1,j&0xffffffff)
 def emit(op,*a):
  buf.extend(struct.pack('<4HI',len(args)//8,len(a),1001,op,0))
  for t,v in a:args.extend(I(t,v))
 def proc(name,*a):emit(20,(2,crc(name)),*a)
 def literal(t):return s[t[1]:s.index(0,t[1])]
 emit(26003);emit(26101);proc('SetVisibleNPCChara',number(0))
 proc('SetVisibleControlChara',number(0));emit(26004)
 if num==1340:emit(26000,*entries[1:4])
 proc('SqProcInitialize');proc('SqProcSetup')
 common=seq(g('seq/prog_common_0.07.10.xq'))
 available={crc(n):n for n in common}
 # Shared command numbers differ between releases. Keep the 2's motion,
 # placement, camera track, line order and start/end timing.
 cmds={11004:21003,11013:21200,11015:21300,11016:21301,11030:21214,
       11046:21209,11060:21204,11062:21302,11064:21305,
       14002:13402,14010:13410,14016:13401,14019:21211,14020:13404,
       15203:25500,16026:20012,27006:25002}
 for at,c,dst,op,_ in struct.iter_unpack('<4HI',code):
  q=entries[at:at+c]
  if op==500:emit(op,*q);continue
  t=q[0][1];v=q[1:]
  if op==2110:
   if t==16023:continue
   if t==14016:assert v[1]==number(0);v=v[:1]+v[2:]
   if t==11004:v=v[1:3]
   if t==14019:continue # legacy culling property, the 3 uses its own bounds
   if t==14020:continue # local pad orientation is already zero
   emit(cmds[t],*v)
   continue
  assert op==20
  if t in (crc('CutInfo'),crc('SetVisibleNPCChara')):continue
  if t==crc('StartCut'):emit(26002,v[0]);continue
  if t==crc('AssignCharacterBaseLQ5'):
   proc('AssignCharacterBaseLQ',*v,number(-1));continue
  if t==crc('LoadCharacterDirect3'):proc('LoadCharacterDirect',*v);continue
  if t==crc('WaitCloseWindow3'):proc('WaitCloseWindow',*v);continue
  if t==crc('SetDriveCharaMot_Sys'):v.append(number(0))
  if t in (crc('LookatChara'),crc('LookatPos')):v.append(number(0))
  if t==crc('LoadMotion')and literal(v[1])==b'NONE':
   # The second protagonist of YKW3 also has human skeletal animation.
   # The older "girl" file holds the corresponding variant of the source.
   v[1]=v[2]
  assert t in available,hex(t)
  proc(available[t],*v)
 n=len(buf)//12
 funcs=funcs[:10]+struct.pack('<H',n)+funcs[12:]
 labels=labels[:8]+I(n)
 out=bytearray(src[:32])
 struct.pack_into('<H',out,14,n);struct.pack_into('<H',out,18,len(args)//8)
 for i,chunk in zip((6,8,12,16,22),(funcs,labels,buf,args,s)):
  struct.pack_into('<H',out,i,len(out)//4);out+=raw(bytes(chunk))
 parsed=seq(bytes(out))['Main']
 assert len(parsed)==n and parsed[-1][0]==500
 return bytes(out)

