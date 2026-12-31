from pathlib import Path
import zipfile,hashlib,json,sys,os
with zipfile.ZipFile('../Release123/Published/YKW3-PC-Builder.zip') as before, zipfile.ZipFile('Final/YKW3-PC-Builder.zip') as after:
 names=set(before.namelist())
 assert names==set(after.namelist())
 updates={key for key in names if before.read(key)!=after.read(key)}
 assert updates=={'SHA256SUMS.txt','Update.txt','Builder/bootstrap.py','Builder/enhance.py','Builder/downloads.json','Licenses/Components.txt'},updates
 for key in names:assert after.read(key)==(Path('FromPublic123')/key).read_bytes(),key
 for key in updates:
  if key.startswith('Builder/'):
   assert after.read(key)==(Path('Lab')/key).read_bytes()==(Path('Fresh')/key).read_bytes()
 for file in ('Engine.zip','Launcher.zip'):assert (Path('../Release123/Published')/file).read_bytes()==(Path('Final')/file).read_bytes()
 print(len(names),'signed files matched in fresh install and upgrade, changes:',sorted(updates))
sys.path.insert(0,str(Path('FromPublic123/Builder').resolve()))
import bootstrap
rt=Path(os.environ['TEST_RT'])
assert bootstrap.gpu_name().startswith('NVIDIA')
assert bootstrap.radeon_device(bootstrap.dxgi_adapters()) is None
print('Production probe:',bootstrap.gpu_name(),bootstrap.torch_package(bootstrap.gpu_name()))

