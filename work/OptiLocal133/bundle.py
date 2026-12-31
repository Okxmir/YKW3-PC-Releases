from pathlib import Path
import zipfile,hashlib
file=Path('Launcher-Opti-Local.exe')
data=file.read_bytes()
s=data.replace(b'\x11'+'By Okami'.encode('utf-16le')+b'\0',b'\xff',1).replace(b'\x00',b'').lower()
assert all(x not in s for x in (b'okami',b'yokaiwatch3-1080p',b'\\desktop\\ykw3',b'\\work\\',b'begin private key',b'\\banquetest\\',b'\\optilocal133\\'))
assert Path('Engine.exe').read_bytes() in data
assert Path('Optimized.exe').read_bytes() not in data
folder=Path('Test-Opti-Local.zip')
with zipfile.ZipFile(folder,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 z.write(file,file.name)
with zipfile.ZipFile(folder) as z:
 assert z.namelist()==[file.name] and z.read(file.name)==data
print(folder.stat().st_size,hashlib.sha256(data).hexdigest())

