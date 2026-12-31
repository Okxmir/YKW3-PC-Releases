"""Create isolated private test archives. Never imported by the playable build."""
from world import *
from labarc import archive

def arrive(edits,k,x,y,z,rot):
 s='t102g00';path='data/map/'+s+'/mapenv.pck'
 p=gate_test();e=unpack(g(path))
 ps='PS_t102g00_'+k
 e[s+'_funcpt.bin']=e[s+'_funcpt.bin'].replace(b'PS_t102g00_t101g00',ps.encode()).replace(b'\x00t101g00\x00',b'\x00'+k.encode()+b'\x00')
 p[path]=xp(e);edits.update(p)
 mm=mapfile(k,k+'.pck');u=unpack(edits[mm]);d=u[k+'_layout.bin']
 recs=records(d);n=u32(d,24)
 assert u32(recs[n+1])==0xba3db04f
 recs[0]=recs[0][:8]+I(n+1)
 recs.insert(n+1,recs[1][:8]+I(crc(ps))+struct.pack('<4f',x,y,z,rot))
 u[k+'_layout.bin']=rebuild(d,recs);edits[mm]=xp(u)
def main():
 import argparse
 p=argparse.ArgumentParser()
 p.add_argument('slot');p.add_argument('target')
 p.add_argument('where',nargs='*',type=float)

 p.add_argument('--boss',action='store_true')
 p.add_argument('--street',action='store_true',help='Start the cabin test on the public street')
 p.add_argument('--reference-boss',action='store_true')
 p.add_argument('--no-npc',action='store_true')
 p.add_argument('--story',choices=['arena','field','script'])
 p.add_argument('--scene-only',type=int,choices=[1230,1250,1340,1350,1500,1510,1520])
 p.add_argument('--cleared',action='store_true')
 p.add_argument('--scenario',choices=['after','next','loss','win','back'])
 p.add_argument('--simple',action='store_true')
 p.add_argument('--no-mesh',action='store_true')
 p.add_argument('--no-foes',action='store_true')
 p.add_argument('--rail',type=float,nargs=3,metavar=('TRANSITION','HEIGHT','AIM'))
 args=p.parse_args(sys.argv[4:])
 if args.street and args.target!='cabin':p.error('--street is for cabin only')
 assert re.fullmatch('[A-Z][0-9]?',args.slot)
 path=(LAB if args.slot in ('A','B') or len(args.slot)>1 else LOCAL)/('Slot'+args.slot)/'romfs';path.mkdir(parents=True,exist_ok=True)
 e=world(FLOORS);l=localized(FLOORS)
 if args.boss:
  from guardians import include_bosses
  include_bosses(e,l,not args.no_npc,args.story,not args.simple)
 if args.target.isdigit():
  k=FLOORS[int(args.target)-1]
  assert len(args.where)==4
  arrive(e,k,*args.where)
  if args.scenario:
   from guardians import script_table,AREAS
   from scenes import flag,event,tag,with_scenes,TODAY,condition,word
   m=mapfile(k,k+'.pck');u=unpack(e[m])
   i=FLOORS.index(k);done=DEFEATED[i]
   assert args.boss and args.story=='arena'
   normal=with_scenes(k,[(38,AREAS[i],b'',[(13612,rdstr(strings(com2),groups2[BOSSES[i]][7]),ARENAS[i])]),(80,BOSSES[i],b'',[flag(done,1)]),(81,BOSSES[i],b'',[])],'arena')
   if args.scenario in ('after','next','back'):
    target=FLOORS[0] if args.scenario=='back' else FLOORS[7]
    x,y,z,direction=pos(target)[crc('PS_t103d50_'+target)]
    acts=[flag(DEFEATED[-1],1),flag(crc(tag(1340)),1),flag(crc(tag(1350)),1),(14025,word(TODAY),int(args.scenario=='after')),(13609,target,x,y,z,180,1)]
   elif args.scenario=='win':
    acts=[flag(crc(tag(1340)),1),(14025,word(TODAY),1)]+next(ops for ev,n,test,ops in normal if ev==80)
   else:acts=next(ops for ev,n,test,ops in normal if ev==81)
   script_table(k,u,[(17 if i<7 else 38,AREAS[i],b'',acts)])
   e[m]=xp(u)
  if args.cleared:
   from guardians import script_table,AREAS
   from scenes import flag,event,tag
   m=mapfile(k,k+'.pck');u=unpack(e[m])
   # A local, test-only activation south of the rope. Reload the circle
   # on a copy of the test save, never in the player's installation.
   script_table(k,u,[(38,AREAS[7],b'',[flag(DEFEATED[-1],1),flag(crc(tag(1340)),1),flag(crc(tag(1350)),1),(13609,'t103d48',0,0,110,180,1)])])
   e[m]=xp(u)
  if args.scene_only:
   from guardians import script_table,AREAS
   from scenes import flag,event
   assert args.story and args.boss
   m=mapfile(k,k+'.pck');u=unpack(e[m])
   # Test the specified cut in isolation without changing battle data.
   sc=args.scene_only
   actions=[event(sc)]
   if sc==1350:actions.extend([flag(DEFEATED[-1],1),(13235,)])
   script_table(k,u,[(17 if k!=FLOORS[7]else 38,AREAS[FLOORS.index(k)],b'',actions)])
   e[m]=xp(u)
  if args.reference_boss:
   from guardians import script_table,AREAS
   m=mapfile(k,k+'.pck');u=unpack(e[m])
   script_table(k,u,[(17,AREAS[FLOORS.index(k)],b'',[(13612,'ev51_btl0010','t100b52')])])
   e[m]=xp(u)

  if args.no_mesh or args.no_foes:
   key=mapfile(k,k+'.pck');u=unpack(e[key])
   if args.no_mesh:u.pop(k+'_mesh.cfg.bin',None)
   if args.no_foes:u.pop(k+'_enc_pos.cfg.bin',None)
   e[key]=xp(u)
 elif args.target=='cabin':e.update(gate_test())
 else:assert args.target=='normal'
 if args.rail:
  k=FLOORS[7];path8='data/map/'+k+'/mapenv.pck'
  pk=unpack(e[path8]);pk[k+'.ralcam']=pit_camera(pk[k+'.ralcam'],*args.rail)
  e[path8]=xp(pk)
 print(args,flush=True)
 archive(path,e);archive(path,l,'yw_lg_'+LANG+'.fa')
if __name__=='__main__':main()
