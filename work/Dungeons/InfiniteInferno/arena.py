"""Adjust the boss origin for wheel encounters used on YKW3's battle grid."""
from events import *
PRIVATE_BATTLES=tuple(range(8))
REGULAR_SCRIPT='ii_grid'
REFRESH='II_RefreshGrid'
CMD_END='BattleEvent_OnCmdEnd'
def insert_ops(d,ops,entry='BattleEvent_OnStartEvent',anchor=15410):
 # Existing event functions in the third cartridge contain the boss logic,
 # including the phase switches. Insert only new opcodes at function entry.
 # XQ32 uses global PC values and a contiguous variable table.
 func,labels,instr,arg,strings0=xparts(d)
 entries=[list(v) for v in struct.iter_unpack('<II6HI',func)]
 jumps=[list(v) for v in struct.iter_unpack('<III',labels)]
 fn=next(q for q in entries if rdstr(strings0,q[0])==entry)
 at=fn[2] if anchor is None else next(j for j in range(fn[2],fn[3]) if struct.unpack_from('<H',instr,12*j+6)[0]==anchor)+1
 fn[6]=max(fn[6],2)
 delta=len(ops);added=bytearray()
 for op,*v in ops:
  added+=struct.pack('<4HI',len(arg)//8,len(v),1001,op,0)
  for n in v:
   if isinstance(n,tuple):arg+=I(*n)
   else:arg+=I(3,bits(n))if isinstance(n,float)else I(1,n&0xffffffff)
 for q in entries:
  if q is fn:q[3]+=delta
  elif q[2]>=at:q[2]+=delta;q[3]+=delta
  else:assert q[3]<=at
 for j in jumps:
  if j[2]>=at:j[2]+=delta
 fns=b''.join(struct.pack('<II6HI',*t)for t in entries)
 lab=b''.join(struct.pack('<III',*t)for t in jumps)
 code=instr[:at*12]+added+instr[at*12:]
 out=bytearray(d[:32]);struct.pack_into('<H',out,14,len(code)//12)
 struct.pack_into('<H',out,18,len(arg)//8)
 for i,chunk in zip((6,8,12,16,22),(fns,lab,code,arg,strings0)):
  struct.pack_into('<H',out,i,len(out)//4);out+=raw(chunk)
 before=seq(d);after=seq(bytes(out))
 assert before.keys()==after.keys()
 for key in before:
  segment=after[key];offset=at-fn[2]
  if key==entry:segment=segment[:offset]+segment[offset+delta:]
  assert before[key]==segment,key
 return bytes(out)
def callbacks(d,fish=False,regular=False):
 # Append functions so the PCs and branch tables of the original event
 # remain intact. Registers 3000/3001 are the new actor and its part.
 funcs,labs,code,args,strings0=map(bytearray,xparts(d))
 entries=list(struct.iter_unpack('<II6HI',funcs))
 def put(s):
  off=len(strings0);strings0.extend(s.encode('ascii')+b'\0');return off
 def function(name,argc,lines,labels=()):
  assert not any(e[1]==crc(name) for e in entries)
  pc=len(code)//12
  entries.append((put(name),crc(name),pc,pc+len(lines),len(labs)//12,len(labels),4,0,argc))
  for tag,offset in sorted(labels,key=lambda t:crc(t[0])):
   labs.extend(I(put(tag),crc(tag),pc+offset))
  for dst,op,*params in lines:
   code.extend(struct.pack('<4HI',len(args)//8,len(params),dst,op,0))
   for value in params:
    if isinstance(value,str):value=(24,put(value))
    if not isinstance(value,tuple):value=(1,value)
    args.extend(I(*value))
 def key(s):return (2,crc(s))
 # Use the same native creation and refresh functions as BattleStartEvent.
 # Never duplicate a live grid or override its visibility during a demo.
 function(REFRESH,0,[
  (1001,5009,'BTLMINIMAP_Bg'),
  (1002,33,key('@000@'),(4,1001)),
  (1001,20,key('UpdateMinimap')),
  (1000,11,0),
  (1001,20,key('CreateMinimap')),
  (1001,20,key('BattleMenuMinimap_A_OfsTrg'),0,0),
  (1001,20,key('UpdateMinimap'))],[('@000@',4)])
 if regular:function(CMD_END,5,[(1001,20,key(REFRESH))])
 if fish:
  # The old script already dispatches SetUpCallFriend, but its target
  # function was absent. Use the same opposing flanks as btl_x441_00.
  # Select by actor, not summon count, so respawning one fish is safe.
  function('BattleEvent_SetUpCallFriend',2,[
   (1001,130,(4,3000),7),
   (1002,33,key('@000@'),(4,1001)),
   (1001,15736,(4,3000),(4,3001),2),
   (1000,11,0),
   (1001,130,(4,3000),8),
   (1002,33,key('@001@'),(4,1001)),
   (1001,15736,(4,3000),(4,3001),0)],[('@000@',4),('@001@',7)])
  function('BattleEvent_LoadEndCallFriend',2,[(1001,20,key(REFRESH))])
 funcs=b''.join(struct.pack('<II6HI',*t) for t in sorted(entries,key=lambda r:r[1]))
 output=bytearray(d[:32])
 for field,count in [(4,len(entries)),(10,len(labs)//12),(14,len(code)//12),(18,len(args)//8)]:
  struct.pack_into('<H',output,field,count)
 for field,chunk in zip((6,8,12,16,22),(funcs,labs,code,args,strings0)):
  struct.pack_into('<H',output,field,len(output)//4);output+=raw(bytes(chunk))
 return bytes(output)
def regular_battle(e):
 path='seq/battle/encount/'
 out=path+REGULAR_SCRIPT+'.xq'
 assert out not in b
 e[out]=callbacks(g(path+'btl_x000_00.xq'),regular=True)
def private_battle(e,idx,name):
 path='seq/battle/encount/'
 if idx not in PRIVATE_BATTLES:return name
 out='ii50_btl0'+str(11+idx)+'0'
 src=g(path+name+'.xq')
 assert path+out+'.xq'not in b
 # The three heads (6..8) transfer damage to 9. Hide only that
 # shared body on the enemy minimap, without disabling the actor.
 # Native UpdateMinimap reads 0x04000000 for a fixed, large enemy.
 # Ordinary actors, summons and Hydreux's heads keep their live slots.
 ops=[(15426,9,0x40000000,1)] if idx==0 else [(15426,6,0x04000000,1)]
 if idx in (1,2,4,5):ops.extend([(15749,6,0.0,0.0,-33.0,0.0),(15780,6,2,-95,0)])
 d=insert_ops(src,ops,anchor=15749 if idx==6 else 15410)
 d=insert_ops(d,[(20,(2,crc(REFRESH)))],CMD_END,None)
 e[path+out+'.xq']=callbacks(d,fish=idx==2)
 return out

