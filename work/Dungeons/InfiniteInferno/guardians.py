"""Source boss placement, scripted encounters and isolated combat data."""
from events import *
BASE3=CH+'chara_base_0.03.25.cfg.bin'
COMMON3='data/res/battle/common_enc_0.01.cfg.bin'
PARAM2=CH+'chara_param_0.03a.cfg.bin'
GUARDS=[a[0]for key in BOSSES for a in foes(key)]
def encounter_script(n,h=g):
 return seq(h('seq/battle/encount/'+rdstr(strings(com2),groups2[n][7])+'.xq'))
def script_refs(script):
 return {int(v,16) if t==2 else (v&0xffffffff) for vals in script.values()for op,args in vals for t,v in args if t in (1,2)}
# In addition to the roster, the scripts refer to alternative stat blocks,
# destructible parts and forms. The fishing move summons three more actors.
REFS=set.union(*(script_refs(encounter_script(n)) for n in BOSSES))
OLD_COMMANDS=f('data/res/battle/battle_command_0.04d.cfg.bin')
FISH_CMD=byid(OLD_COMMANDS,0xb2f72c72)[0x5ab3078e]
FISH=rows(OLD_COMMANDS,0x831de266)[FISH_CMD[15]][2:5]
def part_sets():
 # In 2, the group explicitly lists its parts. In 3, each set consists
 # of consecutive actor records starting with the main enemy. Many parts
 # have no separate reference in the event sequence, notably all 3 seals.
 sets={};index=0
 for typ,v,p in cfgrows(f(PARAM2)):
  if typ==0x9cae8d5a:cur,count=v;ids=[]
  elif typ==0xea05f902:ids.append(v[0])
  elif typ==0xf6841736:
   assert count==len(ids) and cur==ids[0]
   sets[cur]=tuple(ids)
 return sets
SETS=part_sets()
REQUIRED=set(GUARDS)|(REFS&stats2.keys())|set(FISH)
PARTS={n:ids for n,ids in SETS.items()if n in REQUIRED}
CAST=[q for ids in PARTS.values()for q in ids]
AUXILIARY=[n for n in CAST if n not in GUARDS]
assert len(CAST)==len(set(CAST))==36 and REQUIRED<=set(CAST) and set(CAST)<=set(stats2)
BODIES=list(dict.fromkeys(stats2[n][1] for n in CAST))
CAPTIONS=list(dict.fromkeys(bases2[n][4]for n in BODIES))
AREAS=[0x39777e36,0x95c2313a,0x8cd9007b,0x5cd9d105,0x45c2e044,0x6eefb387,0x77f482c6,0xf462372c]
ACT=0xea05f902
COLLISION=CH+'chara_collision_0.01.cfg.bin'
OLD_COLLISION=CH+'chara_collision_0.01a.cfg.bin'
MODEL,HITBOX=0xf068376c,0xe3881582
# Porcinator also appears in two non-Inferno stat records. A private base
# key keeps the same model number and costume without adding targets to them.
MODEL_KEYS={n:crc('ii_model_%08x'%n) for n in BODIES if n in bases3}
assert set(MODEL_KEYS)=={crc('x111010')} and not set(MODEL_KEYS.values())&bases3.keys()
def boss_model(n):return MODEL_KEYS.get(n,n)
def boss_targets(e):
 # Each model owns all shapes up to the next model. Keep the native
 # prefix (including unattached shapes) and the original numeric types.
 d=g(COLLISION);old=f(OLD_COLLISION);out=records(d)
 present=set(byid(d,MODEL));extra=set();take=False
 for k,v,p in cfgrows(old):
  if k==MODEL:
   take=v[0] in BODIES and boss_model(v[0]) not in present
   if take:
    assert boss_model(v[0]) not in extra
    extra.add(boss_model(v[0]))
  if take:
   assert k in (MODEL,HITBOX)
   out.append(base(old,p,1)+I(boss_model(v[0])) if k==MODEL else row(old,p,len(v)))
 assert u32(out[0])==0x2088bcb2 and u32(out[0],8)==len(present)
 out[0]=out[0][:8]+I(len(present)+len(extra))
 e[COLLISION]=rebuild(d,out)
def refhead(d,kind):
 return next(base(d,p,len(v)) for key,v,p in cfgrows(d) if key==kind)
def formatted(d,kind,values):
 hdr=refhead(d,kind);entries=[]
 for v in values:
  assert len(v)==hdr[4],(hex(kind),len(v),hdr[4])
  entries.append(hdr+I(*v))
 return extend(d,kind,entries)
def titledata(l):
 path=namesfile(LANG);old=source_text(namesfile(OLD));d=target_text(path);kind=0x2240ea93
 existing=byid(d,kind);src=byid(old,kind);added=[];t=strings(d)
 for key in CAPTIONS:
  if key in existing:continue
  t2=src[key];values=list(t2)
  assert all(t2[j]==0xffffffff for j in (2,3,4,6,7,8,9)),fmt(t2)
  label=rdstr(strings(old),t2[5]);values[5]=len(t)
  t+=label.encode('utf8')+b'\0'
  added.append(refhead(d,kind)+I(*values))
 l[path]=extend(d,kind,added,t,len(added))
def affinity(n):
 # YKW2 stores [fire, ice, earth, lightning, water, wind] strengths in
 # six numeric slots. YKW3 holds one strong and one weak element by id.
 order=(1,5,4,3,2,6)
 scales=[fp(x) if x>20 else float(x) for x in stats2[n][22:28]]
 lo=min(scales);hi=max(scales)
 return [order[scales.index(lo)] if lo<1 and scales.count(lo)==1 else 0,
         order[scales.index(hi)] if hi>1 and scales.count(hi)==1 else 0]
assert all(affinity(n)==list(stats3[n][16:18]) for n in REGULAR)
def characterdata(e):
 d=g(BASE3)
 models=[]
 for n in BODIES:
  if n in bases3:
   models.append([boss_model(n),*bases3[n][1:]])
   continue
  v=bases2[n]
  # Retain model, costume, localized caption and original interaction attributes.
  q=list(bases3[crc('x111010')]);q[:11]=v[:11];q[11:13]=[0,0]
  models.append(q)
 e[BASE3]=formatted(d,0x247bf9ea,models)
 d=e[ST3];bt=e[BT3];actors=[];battle=[];commands=[]
 assert not set(CAST)&set(stats3)
 from movelib import actiontable
 for n in CAST:
  src=stats2[n]
  row3=list(stats3[0xb23b5d38]);row3[0]=n;row3[1]=boss_model(src[1]);row3[5:15]=src[2:12]
  # Never register a victory as the unrelated boss used as a type template.
  row3[2:4]=[0,0]
  row3[16:18]=affinity(n)
  actors.append(row3)
  battle.append([n,src[41],src[35],src[34],src[33],*src[36:40],0])
  commands.append(actiontable(n))
 e[ST3]=formatted(d,STAT,actors)
 e[BT3]=formatted(formatted(bt,BATTLE,battle),ACT,commands)
def commontable(e):
 hdr=refhead(com3,0xbf503a9c);plus=[];actors=[];t=strings(com3)
 for n in BOSSES:
  v=groups2[n]
  assert n not in groups3
  name=rdstr(strings(com2),v[7])
  assert crc(name)==n and 'seq/battle/encount/'+name+'.xq'in b
  from arena import private_battle
  name=private_battle(e,BOSSES.index(n),name)
  slots=[]
  for x in foes(n):
   slots.append(len(actors3)+len(actors))
   # YKW3 arena opponents use the neutral grid slot, unlike the wheel.
   actors.append((x[0],x[1],0,*x[3:],0))
  values=list(groups3[0x99c10dbe])
  values[0:8]=[n,*slots,*([0xffffffff]*(6-len(slots))),len(t)]
  values[17:23]=v[17:23]
  t+=name.encode()+b'\0'
  plus.append(hdr+I(*values))
 d=extend(com3,0xbf503a9c,plus,t,len(plus))
 e[COMMON3]=formatted(d,0xc1f27b1b,actors)
def npcrecords(k,e):
 src=npcset(k);pos=npck(k);idx=FLOORS.index(k);ids=set(BODIES)
 seqs=[]
 heads=rows(src,0x9e0a0a10)
 for v in heads:
  if v[0] not in ids:continue
  alias=next(q for q in pos if crc(q.split('.')[0])==v[0])
  seqs.append((v,alias.split('.')[0],pos[alias]))
 assert len(seqs)==len(foes(BOSSES[idx]))
 data=[];pp={};strings2=bytearray();n=len(seqs)
 tmpl=g(mapfile('t103i33','t103i33_npc_set_0.01.cfg.bin'))
 for section,kind,end in [(0xd6bfd49d,0x9e0a0a10,0x6be6ec41),(0x50d50b51,0xe41c054,0x2a3537),(0x66c35994,0x4e685a54,0xc234d66a)]:
  data.append(refhead(tmpl,section)+I(n))
  for j,(v,alias,p)in enumerate(seqs):
   if kind==0x9e0a0a10:rec=refhead(tmpl,kind)+I(*v)
   elif kind==0xe41c054:rec=refhead(tmpl,kind)+I(v[0],j,1)
   else:
    off=len(strings2);strings2+=alias.encode()+b'\0'
    # The pot is a permanent field actor, including after the first
    # victory. Its interaction changes with the day, its presence does not.
    # A missing predicate is a typed zero in the third game's NPC table.
    if idx==7:
     assert rows(src,kind)[0][3]==0
     rec=I(kind,0xff155407,off,0xffffffff,0xffffffff,0,0xffffffff,0,0xffffffff)
    else:
     rec=I(kind,0xff151407,off,0xffffffff,0xffffffff,len(strings2),0xffffffff,0,0xffffffff)
     strings2+=condition(DEFEATED[idx])+b'\0'
    pp[alias+'.npcbin']=p
    e[mapfile(k,alias+'.npcbin')]=p
   data.append(rec)
  data.append(refhead(tmpl,end))
 e[mapfile(k,'npc.pck')]=xp(pp)
 e[mapfile(k,k+'_npc_set_0.01.cfg.bin')]=rebuild(tmpl,data,bytes(strings2),n if idx==7 else 2*n)
def encounters_at(k,u,story=None):
 i=FLOORS.index(k);key=BOSSES[i];done=DEFEATED[i]
 name=rdstr(strings(com2),groups2[key][7])
 assert crc(name)==key
 # The fourth floor's original flag is used by a different YKW3 quest.
 # Never read or write that quest's state. Also gate the last interaction on
 # our own cleared flag instead of the original post-game chapter's flag.
 one=k+'_oneplace_0.01r.cfg.bin'
 if not i and story:
  from scenes import tag
  a0=condition(crc('ev11_1230'));a3=condition(crc(tag(1230)))
  assert u[one].count(a0)==1
  u[one]=u[one].replace(a0,a3)
 if i in (3,7):
  cond=condition(0x7696a8f4 if i==3 else 0x6d410e3c)
  assert u[one].count(cond)==1
  if i==7 and story:
   # The existing map has a separate event for each state at this spot.
   # Remove the unrelated YKW2 quest condition, not any other trigger.
   d=u[one];rr=records(d)
   for j,(kind,v,p)in enumerate(cfgrows(d)):
    if kind==0x2a8a285a:
     assert d[p+5]==0x45
     rr[j]=rr[j][:5]+b"\x55"+rr[j][6:]
   u[one]=rebuild(d,rr,b"",0)
  else:u[one]=u[one].replace(cond,condition(done))
 commands=bridge_events(k)
 commands.append((17 if i<7 else 38,AREAS[i],condition(done),[(13612,name,ARENAS[i])]))
 commands.append((80,key,b'',[flag(done,1)]))
 commands.append((81,key,b'',[flag(done,0),(13609,zone,0,0,320,0,1)]))
 if story:
  from scenes import with_scenes
  commands=with_scenes(k,commands,story)
 script_table(k,u,commands)
def include_bosses(e,l,npcs=True,story=None,full=True):
 from movelib import import_moves
 from arena import regular_battle
 regular_battle(e)
 import_moves(e,l);titledata(l);characterdata(e);boss_targets(e);commontable(e)
 if story:
  from scenes import include_scenes
  include_scenes(e,l,full)
 for k in FLOORS:
  if npcs:npcrecords(k,e)
  key=mapfile(k,k+'.pck');u=unpack(e[key]);encounters_at(k,u,story)
  e[key]=xp(u)

