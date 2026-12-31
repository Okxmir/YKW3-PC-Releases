"""Small, straight-line map command lists in the format of the supplied YKW3."""
from world import *
def condition(key,value=False):
 # This is the flag comparison form found in both games' map trigger tables.
 return base64.b64encode(bytes.fromhex('000000001805352a3d4543000a012800060234')+struct.pack('>I',key)+bytes.fromhex('3200000001')+bytes([120 if value else 121]))
def word(v):return (2,v)
def call(id,*vals):return (20,word(id),*vals)
def flag(id,value):return (14000,word(id),int(value))
def xq(script):
 # Each function owns a consecutive range of opcodes; function lookup is by CRC.
 names=bytearray();params=bytearray();ops=bytearray();funcs=[]
 def put(s):
  p=len(names);names.extend(s.encode('utf8')+b'\0');return p
 for name,actions in script.items():
  idx=put(name);lo=len(ops)//12
  for op,*argv in actions:
   ops+=struct.pack('<4HI',len(params)//8,len(argv),1001,op,0)
   for a in argv:
    if isinstance(a,str):t,v=24,put(a)
    elif isinstance(a,float):t,v=3,bits(a)
    elif isinstance(a,tuple):t,v=a
    else:t,v=1,int(a)
    params+=I(t,v&0xffffffff)
  funcs.append((idx,crc(name),lo,len(ops)//12,0,0,4,0,0))
 out=bytearray(struct.pack('<4s14H',b'XQ32',len(funcs),8,0,0,0,len(ops)//12,0,len(params)//8,0,0,0,0,0,0))
 fns=b''.join(struct.pack('<II6HI',*t)for t in sorted(funcs,key=lambda t:t[1]))
 for i,data in zip((6,8,12,16,22),(fns,b'',ops,params,names)):
  struct.pack_into('<H',out,i,len(out)//4);out+=raw(bytes(data))
 assert set(seq(bytes(out)))==set(script)
 return bytes(out)
def script_table(k,u,commands):
 st=bytearray();table=[I(0xc75590f4,0xffff0101,len(commands))];scripts={};ns=0
 for n,(event,actor,cond,acts) in enumerate(commands,1):
  header=0xff151507 if cond else 0xff155507
  table.append(I(0x2157df17,header,event,actor,0,len(st) if cond else 0,0,0,n))
  if cond:st.extend(cond+b'\0');ns+=1
  scripts['RunCmd_Map'+str(n)]=acts
 tmpl=r[zone+'_trigger.cfg.bin']
 u[k+'_trigger.cfg.bin']=rebuild(tmpl,table,bytes(st),ns)
 u[k+'.xq']=xq(scripts)
def bridge_events(k):
 if k not in BRIDGES:return []
 ev=rows(cfg2(k,'trigger'),0x2157df17)[0]
 assert ev[1]==crc('CA_'+k+'_me01')
 assert condition(BRIDGES[k]) in cfg2(k,'trigger')
 return [(19,ev[1],condition(BRIDGES[k]),[flag(BRIDGES[k],1),(13235,),call(0x08622fbc,1,-1.0,10,1),(14125,5),call(0x08622fbc,1,0.0,10,1)])]

