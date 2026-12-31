"""Read the player's two original European archives. All writes are confined to the lab."""
from pathlib import Path
import sys, itertools, math
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from circle import *
# Select the locale from the actual archive directory of the supplied YKW3 ROM.
def langdata(which,source=None):
 m,t=openrom(sys.argv[which])
 if source is None:
  names=[n for n in t if n.startswith('yw_lg_') and n.endswith('.fa')]
  assert len(names)==1
  source=names[0][6:-3]
 langfile=('yw2_lg_' if which==2 else 'yw_lg_')+source+'.fa'
 reg=t[langfile]
 idx={key:(reg.offset+off,n)for key,off,n in arc_index(memoryview(m)[reg.offset:reg.end])}
 def at(key):
  start,n=idx[key]
  return m[start:start+n]
 return source,idx,at
LANG,target_lang,target_text=langdata(3)
assert LANG in ('en','fr','it','de','es')
OLD,source_lang,source_text=langdata(2,'engb' if LANG=='en' else LANG)
def placefile(lang):return 'data/res/text/system_text_'+lang+'.cfg.bin'
def namesfile(lang):return 'data/res/text/chara_text_'+lang+'.cfg.bin'
def floor_names(orig):
 h,lang=(source_text,OLD) if orig else (target_text,LANG)
 return places(lambda _:h(placefile(lang)))

LAB=Path('D:/YoKaiWatch3-1080p/Verifications/Dungeons/Limbes-lab')
LOCAL=here/'Trials'
FLOORS=tuple('t103d'+str(i) for i in range(41,49))
ANNEX=('t103d49','t103d56')
ALL=FLOORS+ANNEX
def rows(d,t):return [v for k,v,p in cfgrows(d) if k==t]
def byid(d,t):return {v[0]:v for v in rows(d,t)}
def rdstr(d,offset):return d[offset:].split(b'\0')[0].decode('utf8','replace')
def args(d):return [v for k,v,p in cfgrows(d) if len(v)>1]
def textdict(h,kind):return {v[0]:string(v[2]) for v,string in cfg(h('data/res/text/'+kind+'_text_fr.cfg.bin')) if v[2]!=0xffffffff}
def fp(i):return struct.unpack('<f',I(i))[0]
def bits(x):return u32(struct.pack('<f',x))
def signed(i):return i-2**32 if i>=2**31 else i
def native(d,p,i,v):
 t=(d[p+5+i//4]>>(2*(i%4)))&3
 return rdstr(strings(d),v) if t==0 and v!=4294967295 else round(fp(v),5) if t==2 else hex(v) if abs(signed(v))>200000 else signed(v)
def view(d,t=None,lim=100000):
 for id,(k,v,p) in enumerate(cfgrows(d)):
  if t is None or k==t:print(id,hex(k),*(native(d,p,i,x) for i,x in enumerate(v)))
  if id>=lim:break
def charref(h,base,params):
 d=source_text(namesfile(OLD)) if h==f else target_text(namesfile(LANG))
 names={v[0]:rdstr(strings(d),v[5]) for v in rows(d,0x2240ea93)}
 bd=h('data/res/character/chara_base_'+base+'.cfg.bin')
 allbase={v[0]:v for k,v,p in cfgrows(bd) if len(v)>6}
 tables=byid(h('data/res/character/chara_param_'+params+'.cfg.bin'),0x4bc0a14a)
 def lookup(q):
  key=tables[q][1] if q in tables else q
  return names.get(allbase.get(key,[None]*5)[4],hex(key))
 return allbase,tables,lookup
bases2,stats2,name2=charref(f,'0.04c','0.03a')
bases3,stats3,name3=charref(g,'0.03.25','0.03.25')
def env(k):return unpack(f('data/map/'+k+'/mapenv.pck'))
def cfg2(k,suffix):return pack(f,k)[k+'_'+suffix+'.cfg.bin']
def encounters(k):return cfg2(k,'enc_0.03a')
def mapfile(k,n):return 'data/res/map/'+k+'/'+n
def en(k):
 d=encounters(k)
 return rows(d,0xbf503a9c),rows(d,0xc1f27b1b)
def xparts(x):return [expand(x[struct.unpack_from('<H',x,i)[0]*4:]) for i in [6,8,12,16,22]]
def seq(x):
 funcs,labs,code,vs,s=xparts(x)
 va=list(struct.iter_unpack('<II',vs))
 acts=[(op,[(t,rdstr(s,v) if t==24 else fp(v) if t==3 else hex(v) if t==2 else signed(v))for t,v in va[i:i+n]])for i,n,dst,op,u in struct.iter_unpack('<4HI',code)]
 return {rdstr(s,off):acts[lo:hi]for off,fn,lo,hi,*_ in struct.iter_unpack('<II6HI',funcs)}
def npck(k):return unpack(f(mapfile(k,'npc.pck')))
def jump_points(k):
 d=env(k)[k+'_funcpt.bin'];st=strings(d)
 for key,v,p in cfgrows(d):
  if key==0x5ede54a2 and len(v)==2:
   typ=rdstr(st,v[0]);nm=rdstr(st,v[1]);o={}
  elif key==0x446781de and len(v)==2:o[rdstr(st,v[1])]=native(d,p,0,v[0])
  elif key==0xd4e6b83e and o is not None:yield typ,nm,o;o=None
def pos(k):return {v[0]:tuple(fp(i) for i in v[1:5])for l,v,p in cfgrows(pack(f,k)[k+'_layout.bin']) if len(v)>1}
def bp(k):return re.search(b't[0-9]+b[0-9]+',strings(env(k)[k+'_mapenv.bin'])).group().decode()


BOSSES=(0x1400e54c,0x3f2db68f,0x263687ce,0x69771109,0x706c2048,0x5b41738b,0x425a42ca,0xc5c25e05)
def common(h):
 d=h('data/res/battle/common_enc_'+('0.03a' if h==f else '0.01')+'.cfg.bin')
 return d,byid(d,0xbf503a9c),rows(d,0xc1f27b1b)
com2,groups2,actors2=common(f)
com3,groups3,actors3=common(g)
def foes(i):return [actors2[x]for x in groups2[i][1:7] if x!=4294967295]
def fmt(v):return ' '.join((hex(x) if abs(signed(x))>99999 else str(signed(x)))for x in v)
def npcset(k):return f(mapfile(k,k+'_npc_set_0.01b.cfg.bin'))
def unique(k,s,bp):return next(p for p in bp if p.startswith(k) and p.endswith(s))
