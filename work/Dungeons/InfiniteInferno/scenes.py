"""Localize the Inferno encounters without taking over ev11 in the third game."""
from events import *
ARENA_TALK=(1240,1280,1290,1300,1310,1320,1330)
EVENTS=(1200,1230,1250,*ARENA_TALK,1340,1350,1500,1510,1520)
def tag(num):return 'ev86_%04d'%num
def event(num):return call(0xc2c268ca,tag(num))
TODAY=0x9380a713
MILESTONES=(10,20,30,50,100)
def tag2(num):return 'ev51_1200' if num==1200 else 'ev11_%04d'%num
def triggers(e):
 f0=[*BRIDGES.values(),*DEFEATED,*(crc(tag(n))for n in EVENTS),*(crc(tag(1200)+'_%03d'%j) for j in MILESTONES)]
 d=flagset(f0)
 # The source used an explicit reset on a new day. Type 23 in YKW3
 # handles these separately and is cleared by the normal daily reset.
 rr=records(d)
 i,n=next((i,v[1]) for i,(k,v,p)in enumerate(cfgrows(d)) if k==0x45dd598 and v[0]==23)
 group=[u32(item,8)for item in rr[i+1:i+1+n]]
 assert TODAY not in {v[1] for v in rows(d,0xa389a67d)}
 assert max(group)<255
 rr[i]=rr[i][:-4]+I(n+1);rr.insert(i+1+n,rr[i+1][:8]+I(max(group)+1,TODAY))
 e[FLAG]=rebuild(d,rr)
def daily(value):
 # Match the DailyFlag lookup in YKW3's chapter 3b trigger predicates.
 return base64.b64encode(base64.b64decode(condition(TODAY,value)).replace(bytes.fromhex('2a3d4543'),bytes.fromhex('08b21ced')))
def both(a,b):
 x,y=(base64.b64decode(q)for q in (a,b))
 assert x[:6]==y[:6]==bytes.fromhex('000000001805')
 return base64.b64encode(bytes.fromhex('00000000300b')+x[6:]+y[6:]+b'\x8f')
from functools import lru_cache
@lru_cache(maxsize=1)
def variant_keys():
 # The common event archive is shared by the five games. A line might
 # differ by protagonist in one language but be identical in the next.
 out=set()
 for code in ('engb','fr','it','de','es'):
  fetch=langdata(2,code)[2]
  for num in EVENTS:
   name=tag2(num)
   def versions(mode):
    src=fetch('data/txt/ev/'+code+'/'+name+'_'+mode+'_'+code+'.cfg.bin')
    return [(v[:2],v[3],rdstr(strings(src),v[2]))for v in rows(src,0x49f47e89)]
   one,two=versions('m'),versions('f')
   assert len(one)==len(two)
   for x,y in zip(one,two):
    assert x[0]==y[0]
    if x!=y:out.add(x[0])
 return out
def textpair(e,l,num,flatten=False):
 # Use the original male and female language variants. In 3, a single pair
 # of files carries each line and its alternatives in adjacent rows.
 old=tag2(num);new=tag(num)
 def lines(mode):
  data=source_text('data/txt/ev/'+OLD+'/'+old+'_'+mode+'_'+OLD+'.cfg.bin')
  link=f('data/txt/ev/'+old+'_map_'+mode+'.cfg.bin')
  t=rows(data,0x49f47e89);m=rows(link,0xfb358aa1)
  assert len(m)==len(t)
  assert all(q[:2]==r[:2] and q[3]==r[3] for q,r in zip(t,m))
  return data,link,[(r,rdstr(strings(data),q[2]))for q,r in zip(t,m)]
 data,link,male=lines('m');female=lines('f')[2]
 assert len(male)==len(female)
 keys={crc(old+'_%03d'%i):crc(new+'_%03d'%i) for i in [*range(5),*MILESTONES]}
 for i in range(10,510,10):keys[crc(old+'_010_%03d'%i)]=crc(new+'_010_%03d'%i)
 md,td=records(link),records(data)
 text=bytearray();lrows=[];trows=[];seen={}
 for count,(mr,fr) in enumerate(zip(male,female)):
  m,ms=mr;w,ws=fr
  assert m[:2]==w[:2]
  nk,idx=(crc(new+'_010'),count)if flatten else(keys[m[0]],m[1])
  variants=[(0,m,ms)] if mr==fr and m[:2] not in variant_keys() else [(1,m,ms),(2,w,ws),(3,m,ms)]
  for ty,ln,st in variants:
   if st not in seen:
    seen[st]=len(text);text+=st.encode('utf8')+b'\0'
   lrows.append(md[1][:8]+I(nk,idx,ln[2],ty,*ln[4:]))
   trows.append(td[1][:8]+I(nk,idx,seen[st],ty))
 for dst,suffix,src,rows_out,ref,block,nstr in [(e,new+'_map.cfg.bin',link,lrows,md,strings(link),u32(link,12)),(l,LANG+'/'+new+'_'+LANG+'.cfg.bin',data,trows,td,bytes(text),len(seen))]:
  path='data/txt/ev/'+suffix
  assert path not in b
  dst[path]=rebuild(src,[ref[0][:8]+I(len(rows_out)),*rows_out,ref[-1]],block,nstr)
def rename_script(raw_xq,num):
 old=(tag2(num)+'_').encode();new=(tag(num)+'_').encode()
 out=bytearray(raw_xq[:32])
 for off,buf in zip((6,8,12,16,22),xparts(raw_xq)):
  # Only rename caption keys, preserving Shift-JIS motion and model names.
  if off==22:buf=buf.replace(old,new)
  if num==1200 and off==16:
   # The special defeat speeches may read the game-wide loss count.
   # All one-time markers belong to this dungeon only.
   for i in MILESTONES:buf=buf.replace(I(crc(old.decode()+'%03d'%i)),I(crc(new.decode()+'%03d'%i)))
  struct.pack_into('<H',out,off,len(out)//4);out+=raw(buf)
 return bytes(out)
def plain(num):
 return xq({'Main':[call(0x3b10d4cd),call(0x545dff18,'c000000',-1,-1),call(0x545dff18,'y001000',-1,-1),call(0xa777cad6),call(0x7d5a5470,tag(num)+'_010'),call(0x282ca452)]})
def seq_to_ops(d):
 return [(op,*[(t,int(v,16)) if t==2 else v for t,v in args])for op,args in next(iter(seq(d).values()))]
def arena_lines(script):
 # The 3 uses independent child alpha, so move the whole plate and
 # its children as a unit. Restore their stock transforms before any turn.
 def visibility(shown):
  return [(5102,word(crc('BTLTOP_HpBg')),float(shown)),
          (5249,word(crc('BTLMINIMAP_Bg')),0.0 if shown else 100.0,0,1.0,2),
          *((5242,word(crc('BTLTOP_HpBase%02d'%j)),8+131*j,237 if shown else 350)for j in range(3))]
 return xq({'BattleTalkRun':[*visibility(False),*seq_to_ops(script),*visibility(True)]})
SIGN='sysmes_t103d41_01'
SIGN_AREA=0x5e09b296
def first_circle_sign(e,l):
 # Unlike the boss speeches, the plaque next to the eastern passage
 # is looked up in the current map's NPC text for the active hero.
 stem=mapfile(zone,zone+'_npc_text_')
 for hero,original in [('a','g'),('b','h'),('c','g')]:
  mp=f(stem+'map_'+original+'.cfg.bin')
  tx=source_text(stem+original+'_'+OLD+'.cfg.bin')
  assert rows(mp,0xfb358aa1)[0][:2]==rows(tx,0x49f47e89)[0][:2]==(crc(SIGN),0)
  e[stem+'map_'+hero+'.cfg.bin']=mp
  l[stem+hero+'_'+LANG+'.cfg.bin']=tx
def include_scenes(e,l,full=True):
 from arena import PRIVATE_BATTLES
 triggers(e)
 first_circle_sign(e,l)
 for num in EVENTS:
  cut=num in (1340,1350);old=tag2(num)
  textpair(e,l,num,cut and not full)
  dest='seq/event/'+tag(num)+'.xq'
  assert dest not in b
  if num in ARENA_TALK:
   idx=ARENA_TALK.index(num)
   original='seq/event/ev50_btl0%d0.xq'%(11+idx)
   assert original not in b
   script=arena_lines(rename_script(f(original),num))
   e[original]=script
   if idx in PRIVATE_BATTLES:e[original.replace('ev50','ii50')]=script
   e[dest]=plain(num)
   continue
  if cut and not full:e[dest]=plain(num);continue
  src=f('seq/event/'+old+'.xq')
  e[dest]=rename_script(src,num)
  if cut:
   from cinematics import stage_cut,scene_assets
   e[dest]=stage_cut(src,num)
   for original,path in scene_assets(src):e[path]=f(original)
   e['data/res/event/'+tag(num)+'.cfg']=f('data/res/event/'+old+'.cfg')
  path='data/snd/cfg/event/'+old+'.cfg.bin'
  if path in a:e[path.replace(old,tag(num))]=f(path)
def with_scenes(k,commands,mode):
 i=FLOORS.index(k);done=DEFEATED[i]
 trigger,success,loss=commands[-3:];always=commands[:-3]
 if not i:
  always.append((17,0x7636e8f1,condition(crc(tag(1230))),[event(1230)]))
  always.append((38,SIGN_AREA,b'',[call(0x2bb1abc4,SIGN,0)]))
  success[3].append(event(1250))
 loss[3][:]=[flag(done,0),call(0xdff2c43c),(13609,zone,0,0,320,0,0,1),event(1200)]
 if i<7:
  num=ARENA_TALK[i]
  if mode=='field':trigger[3].insert(0,event(num))
  if mode=='arena':always.append((153,BOSSES[i],condition(done),[call(0x6c50ae63,tag(num))]))
  return [*always,trigger,success,loss]
 # First release, daily rematch and resealed interaction are specific
 # to this circle. Never clear the rope when a returning player loses.
 go=trigger[3][-1]
 # The second game distinguishes first contact, today’s attempt and
 # the first actual victory. A lost fight may not unlock the return rope.
 met=crc(tag(1340))
 return [*always,
   (38,trigger[1],condition(met),[event(1340),(14025,word(TODAY),1),go]),
   (38,trigger[1],both(condition(met,True),daily(False)),[event(1500),(14025,word(TODAY),1),go]),
   (38,trigger[1],both(condition(met,True),daily(True)),[event(1520)]),
   (80,BOSSES[i],condition(done),[event(1350),flag(done,1),call(0xdff2c43c),(15312,),(13235,)]),
   (80,BOSSES[i],condition(done,True),[event(1510),call(0xdff2c43c),(15312,)]),
   (81,BOSSES[i],b'',loss[3][1:])]
