from pathlib import Path
import json,hashlib,zipfile,sys
kit=Path(__file__).parent/'Kit'
out=Path(r'D:\YoKaiWatch3-1080p\Verifications\SingleROM\FastBuilder/ETA/Checked.zip')
temp=out.with_suffix('.zip.building')
assert not out.exists() and not temp.exists()
def sha(d):return hashlib.sha256(d).hexdigest()
files={}
binary={'Engine.exe','Builder.exe','Launcher.exe','tools/recomp.exe','tools/ctrx.exe','Builder/codec.dll'}
binary.update(n+'.dll' for n in ('archive','bz2','libcurl','liblzma','libz','lz4','msvcp140','SDL3','spng','turbojpeg','vcruntime140_1','vcruntime140','zstd'))
for p in sorted(kit.rglob('*')):
 if not p.is_file():continue
 name=p.relative_to(kit).as_posix()
 assert name in binary or name=='Readme.txt' or (name.startswith('Builder/') and p.suffix in ('.py','.txt','.json')) or (name.startswith('Licenses/') and p.suffix=='.txt') or (name.startswith('sdk/') and p.suffix in ('.c','.h')),name
 data=p.read_bytes()
 if p.suffix=='.py':compile(data,name,'exec')
 if p.suffix=='.json':json.loads(data)
 s=data.replace(b'\x00',b'').lower()
 for bad in (b'okami',b'yokaiwatch3-1080p',b'\\desktop\\ykw3',b'\\work\\',b'ywhdtx02\x00\x00\x00\x00\x20\x00'):
  assert bad not in s,(p,bad)
 files[name]=data
assert binary<=set(files)
assert {'Builder/graphics.py','Builder/calibrate.py','Builder/entry.py','Builder/downloads.json','Builder/catalog.json','Builder/bootstrap.py','Readme.txt','Licenses/Components.txt'}<=set(files)
files['SHA256SUMS.txt']=''.join(sha(d)+'  '+k+'\n' for k,d in files.items()).encode('ascii')
with zipfile.ZipFile(temp,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for name,data in files.items():z.writestr(name,data)
with zipfile.ZipFile(temp)as z:
 assert z.testzip() is None
 assert set(z.namelist())==set(files)
 for name,d in files.items():assert z.read(name)==d
temp.rename(out)
h=sha(out.read_bytes())
with Path(str(out)+'.sha256').open('x') as f:f.write(h+'  '+out.name+'\n')
print(out, len(files), out.stat().st_size,h)



