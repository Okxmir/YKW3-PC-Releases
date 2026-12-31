"""Verify the new eight-circle data directly against both supplied cartridges."""
from movelib import *
from arena import REGULAR_SCRIPT,CMD_END,REFRESH
from scenes import EVENTS,tag,tag2,condition
from collision import phys,compare
from functools import lru_cache
import hashlib,json
@lru_cache(maxsize=8)
def surfaces(k):
 _,vs,faces,groups=phys(k);result=[]
 for i,face in enumerate(faces):
  (x,y,z),(x1,y1,z1),(x2,y2,z2)=(vs[v]for v in face[:3])
  ax,ay,az=x1-x,y1-y,z1-z;bx,by,bz=x2-x,y2-y,z2-z
  det=ax*bz-az*bx
  if abs(det)>0.01:result.append((i,x,y,z,ax,ay,az,bx,by,bz,det))
 return result
def floors_at(k,x,z):
 for i,ox,y,oz,ax,ay,az,bx,by,bz,det in surfaces(k):
  u=((x-ox)*bz-(z-oz)*bx)/det
  v=(ax*(z-oz)-az*(x-ox))/det
  if min(u,v,1-u-v)>=-1e-5:yield i,y+u*ay+v*by
def height(k,point):
 x,y,z=point[:3]
 return min((abs(y-y1) for i,y1 in floors_at(k,x,z)),default=math.inf)
def locations(d,kind):
 for key,v,p in cfgrows(d):
  if key==kind:yield v[0],tuple(native(d,p,i,v[i])for i in range(1,4))
def ports(data):
 s=strings(data);result={};options=None
 for kind,v,p in cfgrows(data):
  if kind==0x5ede54a2 and len(v)==2:
   typ=rdstr(s,v[0]);nm=rdstr(s,v[1]);options={}
  elif kind==0x446781de and len(v)==2:
   options[rdstr(s,v[1])]=native(data,p,0,v[0])
  elif kind==0xd4e6b83e and options is not None:
   if typ=='MAP_JUMP':
    assert nm not in result
    result[nm]=(options['MapID'],options['JumpFP'])
   options=None
 return result
def current():
 e=world(FLOORS);l=localized(FLOORS);include_bosses(e,l,story='arena')
 return e,l
def coords(e,k):
 u=unpack(e[mapfile(k,k+'.pck')])
 env0=unpack(e['data/map/'+k+'/mapenv.pck'])
 o=u[k+'_oneplace_pos_0.01.cfg.bin']
 for num,p in locations(o,0x4ee9d598):yield k,'object',hex(num),p
 if k+'_enc_pos.cfg.bin' in u:
  for num,p in locations(u[k+'_enc_pos.cfg.bin'],0x9961dace):yield k,'mob',hex(num),p
 for door,(dst,point)in ports(env0[k+'_funcpt.bin']).items():
  if dst not in FLOORS:
   assert dst=='t103i33';continue
  yield dst,'door',point,pos(dst)[crc(point)][:3]

def shape_check(k,packed):
 # Compare all source triangles, and check the actual archive edits leave
 # every vertex, surface material and index in place. Only bridge assignment
 # and visibility ranges should differ.
 nv,nt,ng=compare(k)
 d,verts,faces,groups=phys(k);original=u32(d,8);new=expand(packed)
 assert new[original:original+nv*12]==d[original:original+nv*12]
 tri=list(struct.iter_unpack('<6H',new[original+nv*12:original+(nv+nt)*12]))
 for x,y in zip(faces,tri,strict=True):
  if x==y:continue
  assert k in BRIDGES and x[:4]==y[:4] and x[5:]==y[5:]
  assert groups[x[4]][0]==crc(k+'cl.swcl01-01')
  assert groups[y[4]][0]==crc(k+'cl.swcl01-')
 table,nrows,grid,count,fs=struct.unpack_from('<5I',new,112)
 checked=set()
 for i in range(count):
  start,num,ref=struct.unpack_from('<HHi',new,original+grid+8*i)
  if not num:continue
  ix=struct.unpack_from('<'+'H'*num,new,original+fs+2*start)
  at=original+table+16*ref
  before=struct.unpack_from('<8H',d,at);now=struct.unpack_from('<8H',new,at)
  assert now[:2]==before[:2] and now[6:]==before[6:]
  def sub(v,j):return set()if v[j]==65535 else set(ix[v[j]:v[j+1]+1])
  assert sub(now,4)==sub(before,2)|sub(before,4)
  assert not sub(now,2)
  checked.update(sub(before,2))
 return nt,len(checked)
def check_targets(e):
 def shapes(d):
  groups={};model=None
  for k,v,p in cfgrows(d):
   if k==MODEL:
    model=v[0];assert model not in groups
    groups[model]=[]
   if k==HITBOX and model is not None:groups[model].append(row(d,p,len(v)))
  assert u32(records(d)[0],8)==len(groups)
  return groups
 original=shapes(g(COLLISION));expected=shapes(f(OLD_COLLISION))
 target=shapes(e[COLLISION])
 assert target=={**{boss_model(n):expected[n] for n in BODIES if n in expected},**original}
 assert not (set(target)-set(original)) & {v[1] for v in stats3.values()}
 aliases=byid(e[BASE3],0x247bf9ea)
 for n,alias in MODEL_KEYS.items():
  assert aliases[alias][1:]==aliases[n][1:]==bases3[n][1:]
 assert records(e[COLLISION])[1:len(records(g(COLLISION)))]==records(g(COLLISION))[1:]
 markers={crc('pintage%02d'%i):('pintage%02d'%i).encode() for i in range(1,5)}
 assert {n for n in BODIES if boss_model(n) not in target}=={crc('x101010')}
 for model in set(BODIES)&expected.keys():
  path,=[p for p in b if p.startswith('data/character/') and p.endswith('_p00.xc') and crc(p.split('/')[-1][:-7])==model]
  bones=expand(unpack(g(path))['RES.bin'])
  assert target[boss_model(model)]
  for r in target[boss_model(model)]:
   key=u32(r,len(r)-36)
   if key:assert markers[key] in bones,path
 for head in ('x102010','x103010','x104010'):
  shape,=target[crc(head)]
  assert shape[-40:]==I(2,crc('pintage01'),0,0,0xfffffffa,3,6,0,0,0)
def check_demo(anim):
 # Match the actual motion played by both VMs, not the name of the script.
 path='seq/battle/spcmnd/'+anim+'.xq'
 original=seq(f(path));port=seq(g(path))
 def motion(script,opcode):
  arg,=[args[1] for op,args in script['SpecialCmnd_Run'] if op==opcode]
  assert arg[0]==2
  return int(arg[1],16)
 def camera(script,read):
  asset,=[x for _,args in script['SpecialCmnd_ResBuild'] for t,x in args
          if t==24 and '/' in x and x.endswith('_spi')]
  return read('data/character/'+asset+'.xv')
 assert camera(original,f)==camera(port,g)
 key=motion(original,6852)
 assert motion(port,11017)==key
 model=anim[3:]
 file='data/character/'+model+'/'+model+'_p20.xc'
 assert key in {u32(data,28) for n,data in unpack(f(file)).items() if n.endswith('.mtninf')}
 moves=unpack(g(file))
 assert I(key) in moves['000.mtninf2'] and moves['000.mtn3']
 # The translated title belongs to the selected cartridge's language archive.
 card='data/menu/skill_telop/'+LANG+'/'+anim+'.xi'
 assert card in target_lang and target_text(card),card
def check_sources(e,l):
 # Assert the preexisting game data is unaltered in the extended sections.
 cabin_id='t103i33'
 before=pack(g,cabin_id)
 after=unpack(e[mapfile(cabin_id,cabin_id+'.pck')])
 assert before.keys()==after.keys()
 script,layout=cabin_id+'.xq',cabin_id+'_layout.bin'
 assert {file for file in before if before[file]!=after[file]}=={script,layout}
 assert list(seq(before[script]))==['RunCmd_Map1']
 assert seq(before[script])['RunCmd_Map1'][0][1][1]==(24,'txt_lock_t103i33_01')
 assert seq(after[script])=={'RunCmd_Map1':[(13609,[(24,FLOORS[0]),(1,0),(1,0),(1,362),(1,180),(1,1)])]}
 original=bytearray(before[layout])
 point,=[p for _,v,p in cfgrows(original) if v and v[0]==crc('PS_t103d41_t103i33')]
 struct.pack_into('<4f',original,point+12,-284,0,6,0)
 assert original==after[layout]
 check_targets(e)
 sections={COLLISION:[MODEL,HITBOX],ST3:[STAT],BT3:[BATTLE,ACT],COMMAND:[comm,eff],LINK:[0x479be699],
  SK:[sk],COMBATSK:[bsk,0xcc5fb448,0x81b98608],BASE3:[0x247bf9ea],COMMON3:[0xbf503a9c,0xc1f27b1b],
  AI:[0x8682d24d,0x33171bdd],BOSS:[0xa4baa699,0xd7b8fa1d],FLAG:[0xa389a67d],
  batfile('enc_chr_act_prm_0.01'):[0xa03cdc51]}
 for k,what in sections.items():
  for kind in what:
   before=rows(g(k),kind);new=rows(e[k],kind)
   assert before and len(before)<=len(new)
   if k==FLAG:
    assert not (collections.Counter(before)-collections.Counter(new))
   else:assert new[:len(before)]==before,(k,hex(kind))
 for q in e:
  if q in b:assert q in sections or q==CONFIG or q==mapfile('t103i33','t103i33.pck')or q.startswith(('data/map/t103d4','data/res/map/t103d4')),q
  assert 't102g00' not in q and not any(m in q for m in ['t103d49','t103d50','t103d56'])
 orig,added=maps(g),maps(lambda _:e[CONFIG])
 for key in orig:assert orig[key]==added[key],key
 t3=byid(e[ST3],STAT);ab=byid(e[BT3],BATTLE)
 for n in [*CAST,*REGULAR]:
  used=UNIQUE.get(n,n);v=stats2[n]
  assert t3[used][1]==(boss_model(v[1]) if n in CAST else v[1]) and t3[used][5:15]==v[2:12]
  assert list(t3[used][16:18])==affinity(n)
  assert ab[used][1:9]==(v[41],v[35],v[34],v[33],*v[36:40])
 cmds=byid(e[COMMAND],comm);fx=rows(e[COMMAND],eff)
 sks=byid(e[SK],sk);bsk3=byid(e[COMBATSK],bsk)
 assert cmds[command_id(0x47a5f7fe)][3:5]==(0xa26c7169,1536)
 assert cmds[0x47a5f7fe]==c3[0x47a5f7fe]
 assert cmds[0xcb8b3e3c][3:5]==(0xa26c7169,1024)
 owners=byid(e[BOSS],0xa4baa699)
 bindings={}
 for kind,v,p in cfgrows(e[BOSS]):
  if kind==0xa4baa699:owner=v[0]
  if kind==0xd7b8fa1d and owner in CAST:bindings[owner]=v
 slots=byid(e[BT3],ACT)
 enabled=set()
 decisions={}
 for kind,v,p in cfgrows(e[AI]):
  if kind==0x8682d24d:current_ai=v[0];decisions[current_ai]=[]
  if kind==0x33171bdd:decisions[current_ai].append((v[0],v[2]))
 for actor in CAST:
  act=ACTIONS[actor]
  weighted=[]
  for j,(x,w) in enumerate(zip(act[5:13],act[13:21])):
   if (actor,x) in ((0xfbffb973,0x82c9e26a),(0xe770695a,0x8fd9801b)):
    assert w==0
    w=3
   if not x:continue
   assert slots[actor][5+j]==skill_id(x)
   if not w:continue
   weighted.append((command_id(x),w))
   if c2[x][2]==5:
    assert slots[actor][13+j]==1 and slots[actor][21]==actor
    assert bindings[actor]==(1,scoped(actor,'ai'))
    assert cmds[command_id(x)][1]==5 and sks[skill_id(x)][1:3]==(4,command_id(x))
    enabled.add((actor,x))
  assert (actor in owners)==bool(weighted)
  assert decisions.get(scoped(actor,'ai'),[])==weighted
 assert {x for _,x in enabled}=={n for n in SKILLS if c2[n][2]==5}
 for group in BOSSES:
  name=rdstr(strings(e[COMMON3]),byid(e[COMMON3],0xbf503a9c)[group][7])
  program=seq(e['seq/battle/encount/'+name+'.xq'])
  actors={v[0] for v in foes(group)}
  actors.update(int(args[2][1],16) for ops in program.values() for op,args in ops
                if op==15713 and args[2][0]==2)
  assert any(actor in actors for actor,_ in enabled),name
 assert cmds[0x5ab3078e][1:5]==(3,6,0xad3db01e,1024)
 assert fx[cmds[0x5ab3078e][8]][2:5]==FISH
 bt=e[COMBATSK]
 types={v[0]:base(bt,p,len(v)) for k,v,p in cfgrows(bt) if k==bsk}
 demos=set()
 for n in SKILLS:
  cid=command_id(n);sid=skill_id(n)
  assert cmds[cid][5]==sid
  if c2[n][2]==5:
   anim=rdstr(strings(raw2),c2[n][9])
   assert types[sid]==types[0x1d46a185] and types[sid][6]&0x30==0
   assert rdstr(strings(bt),bsk3[sid][6])==anim and sks[sid][10]==cid
   check_demo(anim)
   demos.add(anim)
  if sid:
   assert sid in bsk3 and sid in sks
   if cid not in c3:
    v=c2[n]
    if v[2]==3 and v[3]<=2 and n!=0x5ab3078e:
     assert bsk3[sid][3]<=(1 if v[3]==1 else 0)
     if v[3]<2:assert cmds[cid][3]==0xa26c7169
    else:assert bsk3[sid][3:6]==(v[12],v[8],v[11])
   if cid not in c3:assert sks[sid][5:7]==s2[c2[n][10]][4:6]
  assert all(t==NONE or t<len(fx) for t in cmds[cid][8:])
 assert len(demos)==9
 for n in REGULAR:
  for i,t in enumerate(stats2[n][13:21:2]):
   sid=t3[UNIQUE[n]][19+i*2];orig=c2[t][10]
   if orig:
    assert sid in sks and sid in bsk3
    assert sks[sid][5:7]==s2[orig][4:6]
   assert t3[UNIQUE[n]][20+i*2]==stats2[n][14+i*2]
 for n,ids in [(namesfile(LANG),SKMSG),(textfile(LANG),SKMSG),(messfile(LANG),BMSG)]:
  src=rows(target_text(n),ids)
  assert rows(l[n],ids)[:len(src)]==src
 events=0
 for num in EVENTS:
  name=tag(num)
  text=l['data/txt/ev/'+LANG+'/'+name+'_'+LANG+'.cfg.bin']
  mp=e['data/txt/ev/'+name+'_map.cfg.bin']
  def order(d,k):return [(*v[:2],v[3]) for v in rows(d,k)]
  assert order(mp,0xfb358aa1)==order(text,BMSG)
  for v in rows(text,BMSG):
   line=rdstr(strings(text),v[2]);assert line and chr(65533)not in line
   events+=1
 return events
def check_environment(k,target):
 original=env(k)
 src=list(cfgrows(original[k+'_mapenv.bin']))
 raw=target[k+'_0.01t.cfg.bin']
 _,v,p=list(cfgrows(raw))[3]
 assert u32(raw,36)==crc(k)
 assert rdstr(strings(raw),v[28])=='default_out'
 assert v[47:51]==src[62][1]
 copies=[(47,62),*((52+3*i,67+5*i) for i in range(12)),
         (88,122),(91,122),(94,122),(97,127),(100,132)]
 for off,index in copies:
  _,values,q=src[index]
  assert v[off:off+len(values)]==values
  for j,x in enumerate(values):
   assert native(raw,p,off+j,x)==native(original[k+'_mapenv.bin'],q,j,x)
 for name,d in original.items():
  if name in (k+'_mapenv.bin',k+'_funcpt.bin'):continue
  if k==FLOORS[-1] and name==k+'.ralcam':
   # Compare every point, including both ends of all horizontal paths.
   expected={(8,13):79,(8,16):94,(14,16):-8}
   changes={}
   for n,(a0,a1) in enumerate(zip(cfgrows(d),cfgrows(target[name]),strict=True)):
    assert a0[0]==a1[0] and a0[2]==a1[2]
    for j,(x,y) in enumerate(zip(a0[1],a1[1],strict=True)):
     if x!=y:changes[n,j]=fp(y)
   assert changes==expected,changes
  else:assert target[name]==d,name
def check_callbacks(data,fish=False):
 # Trace the actual packed bytecode on both branches. A missing widget
 # must be recreated only once. Live sprites must not be duplicated.
 functions,labels,code,args,_=xparts(data)
 label_rows=list(struct.iter_unpack('<III',labels))
 fn={t[1]:t for t in struct.iter_unpack('<II6HI',functions)}
 assert list(fn)==sorted(fn) and len(fn)*24==len(functions)
 def trace(name,actor,exists):
  _,_,pc,end,first,count,temps,_,_=fn[crc(name)]
  jmps={k:j for _,k,j in label_rows[first:first+count]}
  reg={3000:actor,3001:0};calls=[]
  while pc<end:
   at,n,dst,op,_=struct.unpack_from('<4HI',code,pc*12);pc+=1
   assert 1000<=dst<1000+temps
   v=[reg[x] if t==4 else x for t,x in struct.iter_unpack('<II',args[at*8:(at+n)*8])]
   if op==5009:
    assert rdstr(xparts(data)[4],v[0])=='BTLMINIMAP_Bg'
    reg[dst]=exists
   elif op==130:reg[dst]=v[0]==v[1]
   elif op==33:
    assert pc<=jmps[v[0]]<=end
    if not v[1]:pc=jmps[v[0]]
   elif op==11:break
   else:
    assert op in (20,15736)
    calls.append(tuple(v))
  return calls
 update=(crc('UpdateMinimap'),)
 assert trace(REFRESH,0,True)==[update]
 assert trace(REFRESH,0,False)==[(crc('CreateMinimap'),),(crc('BattleMenuMinimap_A_OfsTrg'),0,0),update]
 if fish:
  for actor in (6,7,8,7,8,9):
   assert trace('BattleEvent_SetUpCallFriend',actor,True)==([(actor,0,2 if actor==7 else 0)] if actor in (7,8) else [])
  assert trace('BattleEvent_LoadEndCallFriend',7,True)==[(crc(REFRESH),)]
def verify(e,l):
 from scenes import TODAY
 nv=check_sources(e,l)
 check_callbacks(e['seq/battle/encount/'+REGULAR_SCRIPT+'.xq'])
 named=byid(l[namesfile(LANG)],SKMSG)
 placed=places(lambda _:l[placefile(LANG)])
 assert all(placed[crc(k)]==floor_names(True)[crc(k)] for k in FLOORS)
 for n in CAPTIONS:
  title=rdstr(strings(l[namesfile(LANG)]),named[n][5])
  assert title and title!='-' and chr(65533)not in title
 zones=set(FLOORS)
 group=byid(e[COMMON3],0xbf503a9c)
 opponents=rows(e[COMMON3],0xc1f27b1b)
 act=rows(e[BT3],ACT)
 ids=[v[0]for v in act]
 for parent,parts in PARTS.items():
  at=ids.index(parent)
  assert tuple(ids[at:at+len(parts)])==parts
  for i,q in enumerate(parts):
   assert act[at+i][1:4]==ACTIONS[q][1:4]
 flags=[v[1] for v in rows(e[FLAG],0xa389a67d)]
 for n in [*DEFEATED,*BRIDGES.values(),TODAY,*(crc(tag(num))for num in EVENTS)]:assert flags.count(n)==1
 details=[];graph={}
 for i,k in enumerate(FLOORS):
  u=unpack(e[mapfile(k,k+'.pck')]);src=pack(f,k)
  assert u[k+'_layout.bin']==src[k+'_layout.bin']
  # The existing third-game map programs explicitly lock the two ends of
  # the return rope. The original programs and flag operands must agree.
  prog='seq/map/prog_map_'+k+'.xq'
  assert prog not in e and g(prog)==f(prog)
  if i in (0,7):
   enter=seq(g(prog))['MapSeqEnter']
   assert (14001,[(2,hex(DEFEATED[-1]))]) in enter
   rope=crc('CA_'+k+'_rp01ur')
   assert (13210,[(2,hex(rope)),(1,0)]) in enter
  actors=unpack(e[mapfile(k,'npc.pck')])
  sources=npck(k);defs=e[mapfile(k,k+'_npc_set_0.01.cfg.bin')]
  seen=set()
  for typ,fields,off in cfgrows(defs):
   if typ!=0x4e685a54:continue
   actname=rdstr(strings(defs),fields[0])+'.npcbin'
   assert actname in sources and actors[actname]==sources[actname]
   seen.add(actname)
   predicate=native(defs,off,3,fields[3])
   if i==7:
    assert predicate==0 and rows(npcset(k),typ)[0][3]==0
   else:
    assert predicate==condition(DEFEATED[i]).decode()
  assert seen==set(actors) and len(actors)==len(foes(BOSSES[i]))
  for path in a:
   if path.startswith('data/map/'+k+'/') and path.endswith(('.xc','.xi')):assert f(path)==e[path]
  triangles,walls=shape_check(k,e['data/map/'+k+'/'+k+'.xcl'])
  old=ports(env(k)[k+'_funcpt.bin'])
  target_env=unpack(e['data/map/'+k+'/mapenv.pck'])
  check_environment(k,target_env)
  new=ports(target_env[k+'_funcpt.bin'])
  assert set(new)=={n for n,(dst,p)in old.items()if dst in zones|{'t103i33','t103d50'}}
  for name,(dst,p)in new.items():
   if old[name][0]=='t103d50':
    assert {k,dst}=={FLOORS[0],FLOORS[-1]} and p=='PS_t103d50_'+dst
   else:assert old[name]==(dst,p)
  graph[k]=set(dst for dst,p in new.values())
  # The only spot centred beyond a walkable surface is the interaction
  # cone for the suspended pot. Its 75-unit radius includes the entire
  # arrival overlooking the pit. It is not a character position.
  destinations=0
  for area,t,uid,v in coords(e,k):
   if t=='object' and uid==hex(AREAS[7]):
    assert i==7 and v==(0,0,30)
    assert height(k,(0,0,75))<0.1
    continue
   if t=='door':destinations+=1
   assert height(area,v)<=1.01,(k,area,t,uid,v)
  one=u[k+'_oneplace_0.01r.cfg.bin'];positions=u[k+'_oneplace_pos_0.01.cfg.bin']
  assert positions==src[k+'_oneplace_pos_0.01f.cfg.bin']
  boxes=rows(one,0x99a3777b);spawns0=[];parties=[];mobs=[]
  if i!=7:
   v2=cfg2(k,'tbox');v3=u[k+'_tbox_0.01r.cfg.bin']
   positions_by_id=dict(locations(positions,0x4ee9d598))
   assert all(v[0] in positions_by_id for v in boxes)
   assert len(set(v[0] for v in boxes))==len(boxes)
   a2=rows(v2,0x8737f63);a3=rows(v3,0x865a1c20)
   assert [v[0]for v in a2]==[v[0]for v in a3]==[v[4]for v in sorted(boxes,key=lambda v:v[-1])]
   assert sorted(v[-1] for v in boxes)==list(range(len(a3)))
   for x,y in zip(rows(v2,0x93428e85),rows(v3,0x11bf3d44),strict=True):
    assert x[:3]==(y[1],y[3],y[4])
   spawns0=list(locations(u[k+'_enc_pos.cfg.bin'],0x9961dace))
   assert spawns0==list(locations(cfg2(k,'enc_pos'),0x9961dace))
   parties,mobs=en(k)
   d=u[k+'_enc_0.01.cfg.bin']
   assert rows(d,0xbf503a9c)==parties
   for typ,fields,off in cfgrows(d):
    if typ==0xbf503a9c:
     assert base(d,off,len(fields))[6]==0x15 and rdstr(strings(d),fields[7])==REGULAR_SCRIPT
   for x,y in zip(mobs,rows(d,0xc1f27b1b),strict=True):
    assert y==(UNIQUE[x[0]],*x[1:],x[-1])
   for v in rows(u[k+'_enc_pos.cfg.bin'],0x21a5b4b3):assert v[0]in {r[0]for r in parties}
  eid=BOSSES[i];cfg=group[eid];battle=foes(eid)
  assert cfg[17:23]==groups2[eid][17:23]
  assert [opponents[n] for n in cfg[1:7]if n!=NONE]==[(w[0],w[1],0,*w[3:],0)for w in battle]
  program='seq/battle/encount/'+rdstr(strings(e[COMMON3]),cfg[7])+'.xq'
  assert program in b or program in e
  script=seq(e[program] if program in e else g(program))
  baseline=encounter_script(eid)
  check_callbacks(e[program],i==2)
  for fn,ops in baseline.items():
   if fn==CMD_END:assert script[fn]==[(20,[(2,hex(crc(REFRESH)))])]+ops
   elif fn!='BattleEvent_OnStartEvent':assert script[fn]==ops
  if i!=0:assert (15426,[(1,6),(1,0x04000000),(1,1)]) in script['BattleEvent_OnStartEvent']
  # Only the first seven battles have an arena dialogue in the source.
  talk=program.replace('seq/battle/encount/','seq/event/')
  origin=talk.replace('ii50','ev50')
  assert (talk in e)==(origin in a)==(i<7)
  if talk in e:assert e[talk]==e[origin]
  if i==0:
   start=script['BattleEvent_OnStartEvent']
   mask=(15426,[(1,9),(1,0x40000000),(1,1)])
   assert start.count(mask)==1
   assert [o for o in start if o!=mask]==baseline['BattleEvent_OnStartEvent']
   for head in (6,7,8):assert (15717,[(1,head),(1,9),(1,1)]) in start
  cg=seq(u[k+'.xq']);evs=rows(u[k+'_trigger.cfg.bin'],0x2157df17)
  assert len(cg)==len(evs) and {80,81,38 if i==7 else 17}<={x[0] for x in evs}
  if i<7:assert any(x[0]==153 and x[1]==eid for x in evs)
  assert any(op==13612 and q[0][1]==rdstr(strings(com2),groups2[eid][7]) and q[1][1]==ARENAS[i] for acts in cg.values() for op,q in acts)
  assert not any('t102g00'in str(acts) for acts in cg.values())
  report={'map':k,'title':placed[crc(k)],'triangles':triangles,'walls':walls,'landings':destinations,
          'chests':len(boxes),'spawns':len(spawns0),'parties':len(parties),'opponents':len(mobs),
          'levels':sorted({x[1]for x in mobs}),'boss':name2(battle[0][0]),
          'hp':[[stats2[t][2]for t in PARTS[n[0]]] for n in battle]}
  details.append(report)
 for a0,b0 in zip(FLOORS,FLOORS[1:]+FLOORS[:1]):assert b0 in graph[a0] and a0 in graph[b0]
 for key,number in dict(triangles=3327,walls=1310,landings=98,chests=20,spawns=25,parties=42,opponents=112).items():
  assert sum(q[key]for q in details)==number,key
 return dict(language=LANG,stages=details,dialogues=len(EVENTS),dialogue_rows=nv,
             common=hashlib.sha256(b''.join(e[k]for k in sorted(e))).hexdigest())
if __name__=='__main__':
 report=verify(*current())
 print(LANG,report['common'][:16],len(report['stages']),report['dialogue_rows'])
 if '--detail' in sys.argv:
  for x in report['stages']:print(x['title'],x['levels'],x['boss'],x['hp'])
