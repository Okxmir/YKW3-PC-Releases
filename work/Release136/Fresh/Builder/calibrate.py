"""Collect the few alternate frames decoded differently by the native game and FFmpeg.
Private scratch profile, no normal game settings, account, gameplay or saved progress.
"""
from pathlib import Path
import os,json,struct,shutil,time,subprocess
from codec import WORK,EXTRACT,tex_hash
BASE=Path(__file__).resolve().parent
LANG=os.environ['Y3_LANGUAGE']
INDEX=json.loads((BASE/'video.json').read_text('ascii'))
TAG=struct.Struct('<QQQ')
def inspect(name,path):
 want=[tuple(a[:3]) for a in INDEX[name]['variants']]
 got={}
 with path.open('rb') as f:
  for i in range(len(want)):
   key=TAG.unpack(f.read(24))
   buf=f.read(144000)
   if len(buf)!=144000 or key in got:raise ValueError('Incomplete decoder result')
   if tuple(int(tex_hash(b),16)for b in (buf[:96000],buf[96000:120000],buf[120000:]))!=key:raise ValueError('Frame checksum')
   got[key]=buf
  if f.read(1) or set(want)!=set(got):raise ValueError(name)
 return [got[k]for k in want]
def prepare(name):
 info=INDEX[name]; expected=len(info['variants'])
 directory=WORK/'Decoder'
 directory.mkdir(exist_ok=True,parents=True)
 final=directory/(name+'.raw')
 if final.exists():inspect(name,final);return final
 if name.startswith('yw3_evop_0103_')and name[-2:]!=LANG:raise ValueError('Opening language')
 engine=BASE.parent/'Engine.exe'
 rom=Path(os.environ['Y3_ROM']).resolve(strict=True)
 pending=os.environ.get('Y3_PENDING_CODE')
 if pending:
  barrier=Path(pending)
  end=time.monotonic()+3600
  while barrier.exists():
   if time.monotonic()>=end:raise TimeoutError('Native module is still pending')
   try:
    if barrier.read_text()=='failed':raise RuntimeError('Native compilation failed')
   except FileNotFoundError:break
   time.sleep(.25)
 module=Path(os.environ['Y3_CODE']).resolve(strict=True)
 profile=directory/(name+'-'+str(time.time_ns()))
 modules=profile/'modules';modules.mkdir(parents=True)
 shutil.copyfile(module,modules/('yw3_eur_'+LANG+'.dll'))
 host='yw3_evlg_0000' if name.startswith('yw3_evbt_')else 'yw3_evop_0003_eu'
 if name!=host:
  dest=profile/'mods/yw3/Decoder/romfs/mov'/(host+'.moflex')
  dest.parent.mkdir(parents=True)
  src=EXTRACT/'mov'/(name+'.moflex')
  try:os.link(src,dest)
  except OSError:shutil.copyfile(src,dest)
 (profile/'settings.ini').write_text('fullscreen=0\nvolume=0\nframe_interpolation=0\nvsync=0\nhd_textures=0\nhd_movies=0\nai_upscale=0\nonline=0\ncheck_updates=0\nshow_launcher=0\n',encoding='ascii')
 (profile/'frames.idx').write_bytes(b''.join(TAG.pack(*a[:3]) for a in info['variants']))
 cmd=profile/'cmd';cmd.write_bytes(b'')
 env=dict(os.environ,YKW3_TEST_DATA=str(profile),YW2_CONTROL=str(profile),Y3_COLLECT='1',YKW3_ORIGINAL='1',YKW3_TEST_PLANES='1')
 env.pop('YKW3_PACKS',None)
 if name=='yw3_eved_0100':env['YKW3_OFFLINE_YUV']='1'
 target=profile/'frames.raw'
 print('Checking native video frames',name,expected,flush=True)
 with (profile/'decoder.log').open('wb') as f:
  start=time.monotonic()
  proc=subprocess.Popen([engine,'--play',rom],cwd=engine.parent,env=env,stdout=f,stderr=f,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
  try:
   last=-1
   while proc.poll() is None:
    time.sleep(.5)
    size=target.stat().st_size if target.exists() else 0
    elapsed=time.monotonic()-start
    if int(elapsed)//15!=last:
     last=int(elapsed)//15
     print('Decoder',name,size//144024,'/',expected,flush=True)
    if size==expected*144024 or elapsed>140+info['seconds']*3.5:break
  finally:
   if proc.poll() is None:
    with cmd.open('ab') as jobs:jobs.write(b'quit\n')
    try:proc.wait(timeout=30)
    except subprocess.TimeoutExpired:proc.terminate();proc.wait()
 if proc.returncode or not target.exists() or target.stat().st_size!=expected*144024:
  raise RuntimeError('Incomplete native video pass for '+name+'. See '+str(profile/'decoder.log'))
 inspect(name,target);target.rename(final)
 print('Verified alternate frames',name,expected,flush=True)
 return final
def run():
 for n,r in INDEX.items():
  if r['variants'] and (not n.startswith('yw3_evop_0103_')or n.endswith('_'+LANG)):prepare(n)
if __name__=='__main__':run()
