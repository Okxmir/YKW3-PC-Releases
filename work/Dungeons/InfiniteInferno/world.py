"""Only the Infinite Inferno maps and their own data from the two player's cartridges."""
from reference import *
from collision import compatible
from import_zone import cabin,gate_test
import base64

STAT=0x4bc0a14a
BATTLE=0xa9eddadd
CH='data/res/character/'
ST3=CH+'chara_param_0.03.25.cfg.bin'
BT3=CH+'battle_chara_param_0.03.25.cfg.bin'
REGULAR=sorted({v[0] for k in FLOORS[:7]for v in en(k)[1]})
UNIQUE={n:crc('t103d41_%08x'%n) for n in REGULAR}
BRIDGES={FLOORS[0]:0x7ec3a734,FLOORS[2]:0x3ce6a049,FLOORS[4]:0xfa89a9ce}
DEFEATED=(0x133807c7,0xbf8d48cb,0xa696798a,crc("limbes_cercle04_victoire"),0x6f8d99b5,0x44a0ca76,0x5dbbfb37,0x60850f27)
ARENAS='t101b25 t103b05 t100b06 t104b23 t105b23 t106b23 t102b03 t103b35'.split()
FLAG='data/res/sys/flag_config_0.01r.cfg.bin'
CONFIG='data/res/map/map_config.cfg.bin'
def base(d,p,n):return row(d,p,n)[:4+4*((n+19)//16)]
def records(d):return [row(d,p,len(v))for k,v,p in cfgrows(d)]
def extend(d,section,entries,text=None,nstr=0):
 out=records(d);where=next(i for i,(l,v,p)in enumerate(cfgrows(d)) if l==section)
 q=where-1;cnt=u32(out[q],len(out[q])-4)
 assert all(u32(m)==section for m in entries)
 assert u32(out[where+cnt])!=section
 out[q]=out[q][:-4]+I(cnt+len(entries));out[where+cnt:where+cnt]=entries
 return rebuild(d,out,text,u32(d,12)+nstr)
def parameters():
 assert not set(UNIQUE.values()) & set(stats3)
 e={}
 for path,kind in [(ST3,STAT),(BT3,BATTLE)]:
  d=g(path);added=[]
  for key,v,p in cfgrows(d):
   if key!=kind or v[0]not in UNIQUE:continue
   n=v[0];w=list(v);w[0]=UNIQUE[n]
   if kind==STAT:
    assert stats2[n][1]==v[1]
    w[5:15]=stats2[n][2:12]
   else:
    src=stats2[n];w[1:9]=[src[41],src[35],src[34],src[33],*src[36:40]]
   added.append(base(d,p,len(v))+I(*w))
  assert len(added)==len(REGULAR)
  e[path]=extend(d,kind,added)
 # Track distance and approach behavior from the same roaming actors in YKW2.
 q3='data/res/battle/enc_chr_act_prm_0.01.cfg.bin'
 q2=f('data/res/battle/enc_chr_act_prm_0.03a.cfg.bin')
 kind=0xa03cdc51
 additions=[base(q2,p,len(v))+I(UNIQUE[v[0]],*v[1:]) for key,v,p in cfgrows(q2)if key==kind and v[0]in UNIQUE]
 assert len(additions)==len(REGULAR)
 e[q3]=extend(g(q3),kind,additions)
 return e
def flagset(keys):
 d=g(FLAG);recs=records(d);n=u32(recs[0],12)
 prev={v[1]:v[0]for v in rows(d,0xa389a67d)[:n]}
 start=max(prev.values())+1
 assert not set(keys).intersection(v[1] for v in rows(d,0xa389a67d))
 extra=list(dict.fromkeys(keys))
 assert start+len(extra)<=4096
 recs[0]=recs[0][:12]+I(n+len(extra))
 recs[n+1:n+1]=[recs[1][:8]+I(i,q)for i,q in enumerate(extra,start)]
 return rebuild(d,recs)
def mapconfig(floors):
 d=g(CONFIG);text=strings(d)
 out=records(d)
 extra=[k for k in dict.fromkeys([*floors,*(bp(k)for k in floors),*ARENAS]) if k not in maps(g)]
 out[0]=out[0][:8]+I(u32(d,24)+len(extra))
 for key in extra:
  src=maps(f)[key]
  out.insert(-1,out[1][:8]+I(*src[:9],len(text),*src[10:]))
  text+=key.encode()+bytes(1)
 v=rebuild(d,out,text,u32(d,12)+len(extra))
 assert set(maps(lambda _:v))==set(maps(g))|set(extra)
 return v
def localized(floors):
 path=placefile(LANG)
 d=target_text(path);text=strings(d);e={};out=[];names=floor_names(True)
 for key,v,p in cfgrows(d):
  rec=row(d,p,len(v))
  if key==0x0efb9738:rec=rec[:8]+I(v[0]+len(floors))
  if key==0x6ade09a7:
   for q in floors:
    out.append(out[-1][:8]+I(crc(q),0,len(text)));text+=names[crc(q)].encode('utf-8')+b'\0'
    cap='data/menu/map_caption/'+OLD+'/'+q+'.xa'
    if cap in source_lang:e[cap.replace('/'+OLD+'/','/'+LANG+'/')]=source_text(cap)
  out.append(rec)
 e[path]=rebuild(d,out,text,u32(d,12)+len(floors))
 assert places(lambda _:e[path])=={**floor_names(False),**{crc(q):names[crc(q)]for q in floors}}
 return e
def jumps(d,floors,k):
 st=strings(d);out=[];skip=False
 # In the original the two ladders meet via the ground level of the
 # separate Divine Paradise dungeon. Use their existing return points
 # directly without exposing any floor or script of that dungeon.
 if k in (FLOORS[0],FLOORS[-1]):
  other=FLOORS[7] if k==FLOORS[0]else FLOORS[0]
  assert crc('PS_t103d50_'+other) in pos(other)
  st=st.replace(b'\0t103d50\0',b'\0'+other.encode()+b'\0')
  st=st.replace(('PS_'+k+'_t103d50').encode(),('PS_t103d50_'+other).encode())
 for kind,v,p in cfgrows(d):
  if kind==0x5ede54a2 and len(v)==2 and rdstr(st,v[0])=='MAP_JUMP':
   target=rdstr(st,v[1]).split('_')[2]
   if target=='t103d50' and k in (FLOORS[0],FLOORS[7]):target=other
   skip=target not in (*floors,'t103i33')
  if not skip:out.append(row(d,p,len(v)))
  if kind==0xd4e6b83e:skip=False
 return rebuild(d,out,st)
def pit_camera(raw,transition=79.0,height=94.0,aim=-8.0):
 # The field camera of the PC edition uses the 16:9 viewport. Keep the
 # original path in X/Z, the entrance and the separate movie cameras.
 # Raise the last two eye points and tilt down slightly over the ledge
 # so the lid below floor level stays visible before pressing A.
 rail=bytearray(raw)
 sections=list(cfgrows(rail))
 for index,col,value in [(8,13,transition),(8,16,height),(14,16,aim)]:
  tag,values,start=sections[index]
  assert tag==0x414f7791 and len(values)==18
  assert (rail[start+5+col//4]>>(2*(col%4)))&3==2
  struct.pack_into('<f',rail,start+len(base(rail,start,len(values)))+4*col,value)
 return bytes(rail)
def environment(k,floors):
 e=env(k)
 # All eight circles specify the exterior lighting profile. The indoor
 # cave template tinted the entire field blue in evening saves.
 tmpl=unpack(g('data/map/t103d01/mapenv.pck'))
 src3=tmpl['t103d01_0.01t.cfg.bin']
 assert src3.count(I(crc('t103d01')))==src3.count(b't100b24')==1
 d=bytearray(src3.replace(b't100b24',bp(k).encode()).replace(I(crc('t103d01')),I(crc(k))))
 _,v,p=list(cfgrows(d))[3]
 off=p+len(base(d,p,len(v)))
 orig=e.pop(k+'_mapenv.bin');src=list(cfgrows(orig))
 assert rdstr(strings(orig),src[4][1][0])=='MMModelPos'
 struct.pack_into('<4i',d,off+32,*(int(fp(q[0]))for l,q,p in src[5:9]))
 vals=[signed(t[0])for l,t,p in src[12:35:3]]
 for idx,x in zip([18,19,20,21,24,25,26,27],vals):
  struct.pack_into('<i',d,off+4*idx,x)
 assert rdstr(strings(d),v[28])==rdstr(strings(orig),src[38][1][0])=='default_out'
 # Copy both the values and the numeric types (two default arrival
 # coordinates are fractional). YKW3 has three extra weather slots.
 def transfer(index,j):
  t,values,q=src[j]
  assert t==0x414f7791
  for i,val in enumerate(values):
   a=index+i;b0=p+5+a//4;sh=2*(a%4)
   ty=(orig[q+5+i//4]>>(2*(i%4)))&3
   assert ty in (1,2)
   d[b0]=(d[b0]&~(3<<sh)) | (ty<<sh)
   struct.pack_into('<I',d,off+4*a,val)
 transfer(47,62)
 for i in range(12):transfer(52+3*i,67+5*i)
 # The extra rain/night and transition slots use the source's same
 # neutral colour. Preserve both character illumination triples.
 for index in (88,91,94):transfer(index,122)
 transfer(97,127);transfer(100,132)
 e[k+'_0.01t.cfg.bin']=bytes(d)
 e[k+'_funcpt.bin']=jumps(e[k+'_funcpt.bin'],floors,k)
 if k==FLOORS[-1]:e[k+'.ralcam']=pit_camera(e[k+'.ralcam'])
 return xp(e)
def loot(k):
 data=pack(f,k);e={};ids=[]
 if k+'_tbox.cfg.bin'in data:
  src=data[k+'_tbox.cfg.bin'];td=pack(g,'t103d31')['t103d31_tbox_0.01r.cfg.bin']
  ids=[v[0]for v in rows(src,0x8737f63)]
  items=rows(src,0x93428e85)
  assert len(ids)==len(items)
  tr=records(td);out=[tr[0][:8]+I(len(ids))]
  for n,(item,num,rate,_,_) in zip(ids,items):
   assert I(item) in g('data/res/item/item_config_0.03.46.cfg.bin')
   out.extend([tr[1][:8]+I(n),tr[2],tr[3][:8]+I(1,item,0,num,rate,0),tr[4]])
  out.append(tr[-1]);e[k+'_tbox_0.01r.cfg.bin']=rebuild(td,out)
 if k+'_oneplace_0.01h.cfg.bin'in data:
  src=data[k+'_oneplace_0.01h.cfg.bin'];out=[]
  for key,v,p in cfgrows(src):
   if key in (0x6ca198b8,0x70228736):continue
   rec=row(src,p,len(v))
   if key==0x99a3777b:rec=rec[:-4]+I(ids.index(v[4]))
   out.append(rec)
  e[k+'_oneplace_0.01r.cfg.bin']=rebuild(src,out)
  e[k+'_oneplace_pos_0.01.cfg.bin']=data[k+'_oneplace_pos_0.01f.cfg.bin']
 return e
def encounterlist(k):
 from arena import REGULAR_SCRIPT
 src=encounters(k);out=[]
 assert not strings(src)
 for key,v,p in cfgrows(src):
  if key==0xc1f27b1b:out.append(I(key,0xff555508,UNIQUE.get(v[0],v[0]),*v[1:],v[-1]))
  elif key==0xbf503a9c:
   # Only this floor's groups reference the local grid refresh callback.
   r=bytearray(row(src,p,len(v)))
   assert v[7]==0 and r[6]==0x55
   r[6]=0x15
   out.append(bytes(r))
  else:out.append(row(src,p,len(v)))
 return rebuild(src,out,REGULAR_SCRIPT.encode('ascii')+b'\0',1)
def spawns(k):
 src=cfg2(k,'enc_pos');ref=pack(g,'t103d01')['t103d01_enc_pos.cfg.bin'];out=[]
 for key,v,p in cfgrows(src):
  if key==0x9961dace:
   # Coordinates may be literal integers or IEEE floats, including negative
   # integral X/Z values. Retain the source type bits for each field.
   assert v[13]==0
   out.append(I(key)+bytes([17])+src[p+5:p+8]+I(0xffff0155,*v[:14],1,v[-1],0))
  elif key==0x21a5b4b3:out.append(ref[120:128]+I(v[0],v[1],v[2],v[1],*v[6:]))
  else:out.append(row(src,p,len(v)))
 return rebuild(src,out,strings(ref),u32(ref,12))
def terrain(k):
 src=pack(f,k)
 u={q:v for q,v in src.items()if q.endswith(('_layout.bin','_mesh.cfg.bin'))}
 if k in BRIDGES:
  d=src[k+'_trigger.cfg.bin'];rec=records(d)
  rec[1]=rec[1][:8]+I(19)+rec[1][12:]
  u[k+'_trigger.cfg.bin']=rebuild(d,[rec[0][:8]+I(1),rec[1]])
  u[k+'.xq']=src[k+'.xq']
 if k in FLOORS[:7]:
  u[k+'_enc_0.01.cfg.bin']=encounterlist(k)
  u[k+'_enc_pos.cfg.bin']=spawns(k)
 u.update(loot(k))
 return u
def world(floors):
 e={CONFIG:mapconfig(floors),FLAG:flagset([*BRIDGES.values(),*DEFEATED])}
 e.update(cabin());e.update(parameters())
 for k in floors:
  mp='data/map/'+k+'/'
  for q in a:
   if q.startswith(mp)and q.endswith(('.xc','.xi')):e[q]=f(q)
  e[mp+'mapenv.pck']=environment(k,floors)
  e[mp+k+'.xcl']=compatible(k)
  e[mapfile(k,k+'.pck')]=xp(terrain(k))
 return e

