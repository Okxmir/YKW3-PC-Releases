from guardians import *
def batfile(n):return 'data/res/battle/'+n+'.cfg.bin'
def skillfile(n):return 'data/res/skill/'+n+'.cfg.bin'
COMMAND=batfile('battle_command_0.01x')
LINK=batfile('battle_command_link')
SK=skillfile('skill_config_0.03.34')
COMBATSK=skillfile('skill_btl_config_0.03.34')
BOSS=batfile('battle_boss_config_0.01')
ACTORS=f(PARAM2)
ACTIONS=byid(ACTORS,ACT)

comm=0xb2f72c72
eff=0x831de266
sk=0x66b60db3
bsk=0xb3f208a5
raw2=f(batfile('battle_command_0.04d'))
raw3=g(COMMAND)
c2=byid(raw2,comm);c3=byid(raw3,comm)
e2=rows(raw2,eff);e3=rows(raw3,eff)
SKILLS=sorted({x for n in CAST for x in ACTIONS[n][5:13] if x}|((REFS&c2.keys())-c3.keys()))
skraw2=f(skillfile('skill_config_0.03p'))
skraw3=g(SK)
s2=byid(skraw2,sk);s3=byid(skraw3,sk)
b3=byid(g(COMBATSK),bsk)
def textfile(lang):return 'data/res/text/skill_text_'+lang+'.cfg.bin'
st2=source_text(textfile(OLD));st3=target_text(textfile(LANG))
def namedata(d):return {v[0]:rdstr(strings(d),v[5])for v in rows(d,0x2240ea93) if v[5]!=0xffffffff}
names2=namedata(st2);names3=namedata(st3)
AI=batfile('battle_ai_0.01v')
NONE=0xffffffff
BMSG=0x49f47e89
SKMSG=0x2240ea93
def messfile(lang):return 'data/res/text/battle_text_'+lang+'.cfg.bin'
def scoped(key,what):return crc('ii_'+what+'_%08x'%key)
# The European second cartridge leaves these internal animation titles in
# Japanese. The playable version needs a caption for commands shown on a grid.
TRANSLATIONS={
 0x08cc61a9:('Fish Tackle','Charge aquatique','Fischramme','Carica acquatica','Placaje acuático'),
 0x717ce039:('Squid Slap','Claque de calamar','Tintenfischklatscher','Schiaffo di calamaro','Bofetada de calamar'),
 0x981f450c:('Transform','Transformation','Verwandlung','Trasformazione','Transformación'),
 0xd5159833:('Slap','Claque','Klaps','Schiaffo','Bofetón'),
 0xe8a2b004:('Open Eye','Œil ouvert','Auge öffnen','Occhio aperto','Abrir el ojo'),
 0x9262e364:('Bucket Bash','Coup de seau','Eimerschlag','Colpo di secchio','Cubetazo'),
 0xe565d3f2:('Hip Attack','Coup de hanche','Hüftstoß','Colpo d’anca','Golpe de cadera'),
 0xa2c5a922:('Fishing Rod Whip','Fouet de pêche','Angelhieb','Frustata di canna','Latigazo de caña'),
 0x9fa58092:('Squash','Écrabouillage','Plattwalzen','Schianto','Aplastamiento'),
 0x2d855c82:('Katana Slash','Coup de katana','Katanahieb','Fendente di katana','Tajo de katana'),
 0x5a826c14:('Twin Blade Slash','Double entaille','Doppelklingenhieb','Doppio fendente','Tajo doble'),
 0xe875b183:('Squid Slap','Claque de calamar','Tintenfischklatscher','Schiaffo di calamaro','Bofetada de calamar'),
 0x3b1bf91f:('Charge','Charge','Ansturm','Carica','Embestida')}
def move_titles(l,ids,msgs):
 old=byid(st2,SKMSG)
 text=strings(st3);added=[];seen=set(names3)
 for n in ids:
  key=c2[n][1]
  if key in seen or key not in old:continue
  label=TRANSLATIONS[n][('en','fr','de','it','es').index(LANG)] if n in TRANSLATIONS else names2[key]
  row2=old[key]
  assert all(row2[i]==NONE for i in [2,3,4,6,7,8,9])
  added.append(refhead(st3,SKMSG)+I(key,0,NONE,NONE,NONE,len(text),NONE,NONE,NONE,NONE,0,0,0,0))
  text+=label.encode('utf8')+b'\0';seen.add(key)
 l[textfile(LANG)]=extend(st3,SKMSG,added,text,len(added))
 old=source_text(messfile(OLD));d=target_text(messfile(LANG))
 seen={(x[0],x[1]) for x in rows(d,BMSG)}
 text=strings(d);added=[]
 for key,variant,off,_ in rows(old,BMSG):
  if key not in msgs or (key,variant)in seen or off==NONE:continue
  added.append(refhead(d,BMSG)+I(key,variant,len(text)))
  text+=rdstr(strings(old),off).encode('utf-8')+b'\0'
  seen.add((key,variant))
 l[messfile(LANG)]=extend(d,BMSG,added,text,len(added))
def blocks(d,start,end,groups):
 rr=records(d)
 ns=next(i for i,t in enumerate(rr)if u32(t)==start)
 ne=next(i for i,t in enumerate(rr)if u32(t)==end)
 assert ns<ne
 rr[ns]=rr[ns][:-4]+I(len(groups)+u32(rr[ns],len(rr[ns])-4))
 heads={k:base(d,p,len(v))for k,v,p in cfgrows(d)}
 extra=[]
 for group in groups:
  for k,*v in group:
   assert heads[k][4]==len(v)
   extra.append(heads[k]+I(*v))
 rr[ne:ne]=extra
 return rebuild(d,rr)
def command_id(n):
 # The generic punch in YKW3 is also used by other species and has twice
 # Hydreux's attack power. Put that hit in its own command/skill pair.
 return scoped(n,'cmd') if n==0x47a5f7fe else n
def skill_id(n):
 if not n:return 0
 s=c2[n][10]
 return scoped(s,'skill') if command_id(n)!=n else s
def move_weights(n):
 # These two wheel actions had no random weight. The grid needs both an
 # enabled action slot and an AI entry. Use the same weight as Eyedra's
 # special, only in the form that actually owns the command.
 v=ACTIONS[n]
 special={0xfbffb973:0x82c9e26a,0xe770695a:0x8fd9801b}.get(n)
 weights=list(v[13:21])
 if special is not None:
  slot=v[5:13].index(special)
  assert not weights[slot] and c2[special][2]==5
  weights[slot]=3
 return weights
def actiontable(n):
 v=ACTIONS[n];ids=[skill_id(x) for x in v[5:13]]
 # Preserve secondary parts (e.g. inert tentacles) as separate targets,
 # unlike a full actor they must not be asked to make their own decisions.
 active=int(any(ids))
 return [n,*v[1:4],active,*ids,*[int(bool(x and w)) for x,w in zip(ids,move_weights(n))],n if active else 0,1 if active else 2,1]
def ai_tables(e):
 aiblocks=[];bossblocks=[];src=g(AI);dst=g(BOSS)
 old_ai=byid(src,0x8682d24d);old_boss=byid(dst,0xa4baa699)
 for n in CAST:
  ai=scoped(n,'ai')
  assert ai not in old_ai and n not in old_boss
  v=ACTIONS[n]
  choices=[(0x33171bdd,command_id(x),0,w,0,0,0)for x,w in zip(v[5:13],move_weights(n))if x and w]
  if not choices:continue
  aiblocks.append([(0x8682d24d,ai),(0xb77876ab,1),(0x69d364ce,1,3),(0xc2021b2a,len(choices)),*choices,(0xbdb085de,),(0xc8cae85f,)])
  bossblocks.append([(0xa4baa699,n),(0x0989c78e,1),(0xd7b8fa1d,1,ai),(0x763b597a,)])
 e[AI]=blocks(src,0x9a89de55,0xe53b40a1,aiblocks)
 e[BOSS]=blocks(dst,0x2a901e02,0x552280f6,bossblocks)
def grid_command(v):
 cid=command_id(v[0])
 if cid in c3:return c3[cid][3:5]
 t,s=v[2:4]
 if t==2:return 0x4c621045,0
 if v[0]==0x5ab3078e:
  # Native two-flank Call Friend, with three possible species.
  return c3[0x1c373227][3:5]
 if s==6:return 0x4c621045,1024
 if t==5:return 0xd56b41ff,1024
 if s==2:return 0xf92bd625,1536
 # One impact phase for direct attacks, including the heads' fire spell.
 return 0xa26c7169,1536 if v[0]==0x47a5f7fe else 1024
def preparation(v):
 # Map wheel preparation to the native grid profiles. Leave scripted
 # transitions, summons, special actions and Soultimate warnings intact.
 if v[2]==3 and v[3] in (0,1,2) and v[0]!=0x5ab3078e:
  return min(1,v[12]) if v[3]==1 else 0
 return v[12]
def regular_moves(e,skills,extra):
 # Old normal attacks/spells have a YKW3 counterpart with the same skill
 # key. Where power differs give the encounter its own data, never change
 # the player's versions of those moves.
 d=e[ST3];out=[];rev={v:k for k,v in UNIQUE.items()};copied=set()
 for key,v,p in cfgrows(d):
  rec=row(d,p,len(v))
  if key==STAT and v[0] in rev:
   old=stats2[rev[v[0]]];m=list(v)
   for i,n in enumerate(old[13:21:2]):
    j=19+2*i;m[j+1]=old[14+2*i]
    orig=c2[n][10]
    if not orig:continue
    assert orig==v[j]
    z=s2[orig];target=s3[orig]
    if z[4:6]!=target[5:7]:
     clone=scoped(orig,'waza');m[j]=clone
     if clone in copied:continue
     assert clone not in s3
     same=list(target);same[0]=clone;same[5:7]=z[4:6]
     same[7]=c2[n][5]
     pair=list(b3[orig]);pair[0]=clone
     skills.append(same);extra.append(pair);copied.add(clone)
   rec=base(d,p,len(v))+I(*m)
  out.append(rec)
 e[ST3]=rebuild(d,out)
def combat_skills(d,extra,text,count):
 # The YKW3 battle skill file has an optional following span for each skill.
 # Its coefficients are stored in a separate flat table. Reusing an index
 # after appending would alter the duration/damage of unrelated encounters.
 val=0xcc5fb448;span=0x81b98608;content=records(d);lookup={}
 for (kind,v,p),r in zip(cfgrows(d),content):
  if kind==bsk:current=v[0]
  elif kind==span:lookup[current]=r
 copies={scoped(n,'waza'):n for n in s3}
 new=[];nums=[];n0=len(rows(d,val));pair=refhead(d,span)
 # XQ demo names use string offsets. The first combat skill has an
 # integer null instead. Keep native types on copies, including offset 0.
 headers={v[0]:base(d,p,len(v)) for k,v,p in cfgrows(d) if k==bsk}
 blank=refhead(d,bsk);demo=headers[0x1d46a185]
 assert (blank[6]&0x30)==0x10 and demo[6]&0x30==0
 def num(k,t):
  w=int(t)
  if t==w:nums.append(I(val,0xffff1503,k,w&NONE,NONE))
  else:nums.append(I(val,0xffff1903,k,bits(t),NONE))
 commands={skill_id(n):c2[n]for n in SKILLS if skill_id(n)}
 for v in extra:
  hdr=headers[copies[v[0]]] if v[0] in copies else (demo if v[6] else blank)
  new.append(hdr+I(*v))
  if v[0]in copies:
   n=copies[v[0]]
   if n in lookup:new.append(lookup[n])
   continue
  v2=commands[v[0]];lo=len(nums)
  for j in v2[15:]:
   if j==NONE:continue
   effect=e2[j]
   if effect[0]==0x7e496729:
    if v2[5]>1:num(1001,v2[5])
    if effect[2]:num(1002,fp(effect[2]))
   elif effect[0] in (0x8e559f98,0x64d68206,0x13d1b290,0xfddfd3bc,0x1ea8de9f):
    if effect[2]:num(3004,fp(effect[2])*10)
    if effect[5]:num(3005,fp(effect[5]))
   elif effect[0]==0xc6f5004c:num(4001,fp(effect[1]))
  if len(nums)>lo:new.append(pair+I(n0+lo,len(nums)-lo))
 # Both closing markers are unambiguous in the base cartridge.
 def add(start,end,n,rr):
  a=next(i for i,t in enumerate(content)if u32(t)==start)
  z=next(i for i,t in enumerate(content)if u32(t)==end)
  assert a<z
  content[a]=content[a][:-4]+I(u32(content[a],len(content[a])-4)+n)
  content[z:z]=rr
 add(0xa24d79a9,0xddffe75d,len(nums),nums)
 add(0x3465d147,0x4bd74fb3,len(extra),new)
 return rebuild(d,content,text,u32(d,12)+count)
def import_moves(e,l):
 commands=[];links=[];skills=[];extra=[];effects=list(e3);messages=set()
 sfx=rows(skraw2,0xace6c110);bt=g(COMBATSK);text=strings(bt);count=0
 for n in SKILLS:
  v=c2[n];cid=command_id(n);sid=skill_id(n)
  if cid in c3:
   assert cid==n and c3[cid][5]==sid
   continue
  ix=[]
  for j in v[15:]:
   if j==NONE:ix.append(NONE);continue
   effect=e2[j]
   assert any(q[0]==effect[0]for q in e3) or I(effect[0]) in g(batfile("battle_states_effect_0.01o"))
   if effect not in effects:effects.append(effect)
   ix.append(effects.index(effect))
  if n in (0x15f514d1,0x8b918172):
   # White Squall dispels beneficial stat changes. YKW3 reserves the first
   # effect for handling the finishing part of a charged Soultimate only.
   # The second is the actual stat reset and retains its 100% chance.
   assert [effects[t][0] for t in ix if t!=NONE]==[0xf164d584,0x151a707b]
   assert fp(effects[ix[1]][1])==100.0
   ix=ix[1:]+[NONE]
  category=c3[0x1c373227][1:3] if n==0x5ab3078e else v[2:4]
  commands.append([cid,*category,*grid_command(v),sid,NONE,NONE,*ix])
  links.append([cid,sid])
  if not sid:continue
  assert sid not in s3
  z=s2[v[10]]
  # YKW3 combines the two elementary attack categories for Soultimates.
  kind=4 if v[2]==5 else z[1]
  skills.append([sid,kind,cid,z[2],z[3],z[4],z[5],v[5],z[6],int(v[2]==5),cid if v[2]==5 else 0,0,0])
  q=[sid,0,0,preparation(v),v[8],v[11],0,0,0,0,0,0,0,0]
  if v[9]:
   anim=rdstr(strings(raw2),v[9]);assert 'seq/battle/spcmnd/'+anim+'.xq' in b
   q[6]=len(text);text+=anim.encode('ascii')+b'\0';count+=1
  if z[8]!=NONE:
   st=sfx[z[8]]
   q[7:11]=[st[0]-1,*st[1:]]
   messages.update(k for k in st[1:]if k)
  extra.append(q)
 regular_moves(e,skills,extra)
 assert len({q[0] for q in skills})==len(skills)
 e[COMMAND]=formatted(formatted(raw3,comm,commands),eff,effects[len(e3):])
 e[LINK]=formatted(g(LINK),0x479be699,links)
 e[SK]=formatted(skraw3,sk,skills)
 e[COMBATSK]=combat_skills(bt,extra,text,count)
 ai_tables(e);move_titles(l,SKILLS,messages)
