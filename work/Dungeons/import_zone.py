from arc import *
import os
species={v[0] for l,v,p in cfgrows(r[zone+'_enc_0.03a.cfg.bin']) if l==0xc1f27b1b}
local_ids={n:crc('t103d41_%08x'%n) for n in species}
def parameters():
 src=f('data/res/character/chara_param_0.03a.cfg.bin')
 growth={v[0]:v for k,v,p in cfgrows(src) if k==0x4bc0a14a and v[0] in species}
 edits={}
 for prefix,kind in [('',0x4bc0a14a),('battle_',0xa9eddadd)]:
  path='data/res/character/'+prefix+'chara_param_0.03.25.cfg.bin'
  d=g(path);rows=[];added=[]
  for k,v,p in cfgrows(d):
   buf=row(d,p,len(v))
   if k==kind and v[0] in species:
    new=list(v)
    new[0]=local_ids[v[0]]
    if not prefix:
     assert growth[v[0]][1]==v[1]
     new[5:15]=growth[v[0]][2:12]
    added.append(buf[:-len(v)*4]+I(*new))
   rows.append(buf)
  assert len(added)==3 and not set(local_ids.values()) & {v[0]for k,v,p in cfgrows(d) if k==kind}
  n=u32(d,24)
  rows[0]=rows[0][:8]+I(n+3)
  rows[n+1:n+1]=added
  edits[path]=rebuild(d,rows)
 return edits

def treasure():
 base=pack(g,'t103d31')
 td=base['t103d31_tbox_0.01r.cfg.bin']
 ids=[v[0]for k,v,p in cfgrows(r[zone+'_tbox.cfg.bin']) if k==0x8737f63]
 loot=[v for k,v,p in cfgrows(r[zone+'_tbox.cfg.bin']) if k==0x93428e85]
 assert len(ids)==len(loot)==4
 tr=[row(td,p,len(v))for k,v,p in cfgrows(td)]
 out=[tr[0][:8]+I(4)]
 for n,(item,num,rate,_,_) in zip(ids,loot):
  assert I(item) in g('data/res/item/item_config_0.03.46.cfg.bin')
  out.extend([tr[1][:8]+I(n),tr[2],tr[3][:8]+I(1,item,0,num,rate,0),tr[4]])
 out.append(tr[-1])
 sd=r[zone+'_oneplace_0.01h.cfg.bin']
 records=[]
 for k,v,p in cfgrows(sd):
  if k in (0x6ca198b8,0x70228736):continue
  data=row(sd,p,len(v))
  if k==0x99a3777b:data=data[:-4]+I(ids.index(v[4]))
  records.append(data)
 return {zone+'_tbox_0.01r.cfg.bin':rebuild(td,out),zone+'_oneplace_0.01r.cfg.bin':rebuild(sd,records),zone+'_oneplace_pos_0.01.cfg.bin':r[zone+'_oneplace_pos_0.01f.cfg.bin']}
def encounters():
 src=r[zone+'_enc_0.03a.cfg.bin']
 rows=[]
 for key,v,p in cfgrows(src):
  if key==0xc1f27b1b:
   rows.append(I(key,0xff555508,local_ids[v[0]] if '--stock-stats' not in sys.argv else v[0],*v[1:],v[-1]))
  else:rows.append(row(src,p,len(v)))
 out=rebuild(src,rows)
 assert [v[1:7]for k,v,p in cfgrows(out)if k==0xc1f27b1b]==[v[1:] for k,v,p in cfgrows(src)if k==0xc1f27b1b]
 return out
def spawns():
 src=r[zone+'_enc_pos.cfg.bin']
 ref=pack(g,'t103d01')['t103d01_enc_pos.cfg.bin']
 rows=[]
 for key,v,p in cfgrows(src):
  if key==0x9961dace:
   rows.append(I(key,0x55559911,0xffff0155,*v[:14],1,v[-1],0))
  elif key==0x21a5b4b3:
   rows.append(ref[120:128]+I(v[0],v[1],v[2],v[1],*v[6:]))
  else:rows.append(row(src,p,len(v)))
 return rebuild(src,rows,strings(ref),u32(ref,12))
def scripted_jump(u,k,functions,target,x,y,z,angle):
 script=u[k+'.xq']
 blocks=[bytearray(expand(script[struct.unpack_from('<H',script,i)[0]*4:])) for i in [6,8,12,16,22]]
 procs,_,ops,params,txt=blocks
 source=pack(g,'t102g00')['t102g00.xq']
 sample=expand(source[struct.unpack_from('<H',source,12)[0]*4:])
 _,count,dest,op,arg=struct.unpack_from('<4HI',sample,25*12)
 assert op==13609 and count==6
 action=struct.pack('<4HI',len(params)//8,count,dest,op,arg)
 params+=I(24,len(txt),1,x&0xffffffff,1,y&0xffffffff,1,z&0xffffffff,1,angle,1,1)
 txt+=target.encode('ascii')+b'\0'
 hits=0
 for idx,(nm,fn,lo,hi,*_) in enumerate(struct.iter_unpack('<II6HI',procs)):
  if fn in {crc('RunCmd_Map'+str(q)) for q in functions}:
   struct.pack_into('<H',procs,24*idx+10,lo+1)
   ops[lo*12:lo*12+12]=action
   hits+=1
 assert hits==len(functions)
 out=bytearray(script[:32])
 struct.pack_into('<H',out,18,len(params)//8)
 for i,v in zip([6,8,12,16,22],blocks):
  struct.pack_into('<H',out,i,len(out)//4)
  out+=lz(bytes(v)) if len(v)>32 else raw(v)
 u[k+'.xq']=bytes(out)
 return {f'data/res/map/{k}/{k}.pck':xp(u)}
def cabin():
 k='t103i33';u=pack(g,k);d=bytearray(u[k+'_layout.bin'])
 for kind,v,p in cfgrows(d):
  if v and v[0]==crc('PS_t103d41_t103i33'):
   struct.pack_into('<4f',d,p+12,-284,0,6,0)
 u[k+'_layout.bin']=bytes(d)
 return scripted_jump(u,k,[1],zone,0,0,362,180)
def gate_test():
 k='t102g00'
 path='data/map/'+k+'/mapenv.pck'
 env=unpack(g(path))
 v=env[k+'_funcpt.bin']
 v=v.replace(b'PS_t102g00_t101g00',b'PS_t103d41_t103i33').replace(b'\x00t101g00\x00',b'\x00t103i33\x00')
 if '--street' in sys.argv:
  v=env[k+'_funcpt.bin'].replace(b'PS_t102g00_t101g00',b'PS_t103i33_t103g00').replace(b'\x00t101g00\x00',b'\x00t103g00\x00')
 env[k+'_funcpt.bin']=v
 u=pack(g,k);d=bytearray(u[k+'_layout.bin'])
 for kind,v,p in cfgrows(d):
  if v and v[0]==crc('MJ_t102g00_t101g00'):
   struct.pack_into('<4fI3f',d,p+12,639,-24,-27,0,4,50,45,7)
 u[k+'_layout.bin']=bytes(d)
 return {path:xp(env),f'data/res/map/{k}/{k}.pck':xp(u)}
def localize():
 lang='fr'
 path='data/res/text/system_text_'+lang+'.cfg.bin'
 d=g(path);text=strings(d)
 label=places(f)[crc(zone)].encode('utf-8')
 assert crc(zone) not in places(g)
 out=[]
 for key,v,p in cfgrows(d):
  data=row(d,p,len(v))
  if key==0x0efb9738:data=data[:8]+I(v[0]+1)
  if key==0x6ade09a7:out.append(out[-1][:8]+I(crc(zone),0,len(text)))
  out.append(data)
 translated=rebuild(d,out,text+label+b'\0',u32(d,12)+1)
 assert places(lambda _:translated)=={**places(g),crc(zone):label.decode('utf-8')}
 cap='data/menu/map_caption/'+lang+'/'+zone+'.xa'
 return {path:translated,cap:f(cap)}
def first_circle_points(d):
 # Keep inter-room jumps within this floor and the original climb back to t103i33.
 st=strings(d)
 out=[];skip=False;kept=[]
 for kind,v,p in cfgrows(d):
  if kind==0x5ede54a2 and len(v)==2 and st[v[0]:].startswith(b'MAP_JUMP\0'):
   name=st[v[1]:].split(b'\0')[0]
   target=name.split(b'_')[2].decode('ascii')
   skip=target not in (zone,'t103i33')
   if not skip:kept.append(target)
  if not skip:out.append(row(d,p,len(v)))
  if kind==0xd4e6b83e:skip=False
 assert kept.count('t103i33')==1 and kept.count(zone)==4
 return rebuild(d,out)
def files(test):
 edits={'data/res/map/map_config.cfg.bin':mapcfg()}
 mp=f'data/map/{zone}/'; rp=f'data/res/map/{zone}/'
 for k in a:
  if k.startswith(mp) and k.endswith(('.xc','.xi')):edits[k]=f(k)
 env=unpack(f(mp+'mapenv.pck'))
 template=unpack(g('data/map/t103d31/mapenv.pck'))
 d=bytearray(template['t103d31_0.01t.cfg.bin'].replace(b't103b21',b't103b31'))
 _,v,p=list(cfgrows(d))[3]
 base=p+4+4*((len(v)+19)//16)
 struct.pack_into('<4i',d,base+8*4,-427,-452,597,572)
 struct.pack_into('<I',d,base+27*4,400)
 env[zone+'_0.01t.cfg.bin']=bytes(d)
 del env[zone+'_mapenv.bin']
 env[zone+'_funcpt.bin']=first_circle_points(env[zone+'_funcpt.bin'])
 edits[mp+'mapenv.pck']=xp(env)
 data={k:v for k,v in r.items() if k.endswith(('_layout.bin','_mesh.cfg.bin','.xq','_trigger.cfg.bin')) and 'quest' not in k}
 data[zone+'_enc_0.01.cfg.bin']=encounters()
 data[zone+'_enc_pos.cfg.bin']=spawns()
 if '--stock-stats' not in sys.argv:edits.update(parameters())
 data.update(treasure())

 edits[rp+zone+'.pck']=xp(data)
 edits.update(cabin())
 if test:edits.update(gate_test())
 return edits
if __name__=='__main__':
 path=Path(sys.argv[4])
 edits=files('--labgate' in sys.argv)
 path.mkdir(exist_ok=False,parents=True)
 archive(path,edits)
 archive(path,localize(),'yw_lg_fr.fa')

