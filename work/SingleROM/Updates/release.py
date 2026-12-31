"""Package an explicitly approved local kit. No git operations or uploads."""
import argparse, base64, hashlib, json, re, subprocess, zipfile
from pathlib import Path
here = Path(__file__).resolve().parent
def sha(data):
    return hashlib.sha256(data).hexdigest()

def group(name):
    if name in ('Launcher.exe','Builder.exe'):
        return 'Launcher'
    return 'Engine' if name == 'Engine.exe' else 'Tools'

def archive(path, files):
    with zipfile.ZipFile(path, 'x') as out:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026,1,1,0,0,0))
            out.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=7)
    with zipfile.ZipFile(path) as check:
        if set(check.namelist()) != files.keys() or any(check.read(k)!=v for k,v in files.items()):
            raise ValueError(f'Failed to verify {path.name}')

def build(version, kit, dest):
    if not re.fullmatch(r'(?:0|[1-9]\d{0,4})(?:\.(?:0|[1-9]\d{0,4})){2}',version):
        raise ValueError('Expected MAJOR.MINOR.PATCH')
    allowed = set((here/'Files.txt').read_text('ascii').splitlines())
    actual = {p.relative_to(kit).as_posix() for p in kit.rglob('*') if p.is_file()}
    if allowed!=actual or not {'Launcher.exe','Engine.exe','Builder.exe','Builder/entry.py','Licenses/Components.txt'}<=allowed:
        raise ValueError('Unexpected kit contents: '+str(allowed^actual))
    files = {}
    for name in sorted(allowed):
        p=kit/name
        if not p.resolve().is_relative_to(kit.resolve()) or p.stat().st_size>32*1024**2:
            raise ValueError(name)
        data = p.read_bytes()
        if p.suffix=='.py': compile(data,name,'exec')
        if p.suffix=='.json': json.loads(data)
        # Only the exact public Discord credit is intentional. Keep scanning
        # for local account names, paths and secrets everywhere else.
        scan=data
        if group(name)=='Launcher':
            credit=b'\x11'+'By Okami'.encode('utf-16le')+b'\0'
            scan=scan.replace(credit,b'\xff',1)
        s=scan.replace(b'\x00',b'').lower()
        if any(bad in s for bad in (b'okami',b'yokaiwatch3-1080p',b'\\desktop\\ykw3',b'\\work\\',b'ywhdtx02\x00\x00\x00\x00\x20\x00',b'<inverseq>',b'begin private key')):
            raise ValueError('Private data in '+name)
        files[name]=data
    if files['Launcher.exe']!=files['Builder.exe'] or b'YKW3-UPDATE-1' not in files['Launcher.exe'].replace(b'\0',b''):
        raise ValueError('Build the update-enabled launcher first')
    dest.mkdir(parents=True,exist_ok=False)
    lines=['YKW3-UPDATE-1 '+version]
    for part in ('Launcher','Engine','Tools'):
        pack=dest/(part+'.zip')
        selected={k:v for k,v in files.items() if group(k)==part}
        archive(pack,selected)
        lines.append(f'{part} {pack.stat().st_size} {sha(pack.read_bytes())}')
    lines.extend(f'{group(k)} {sha(v)} {k}' for k,v in files.items())
    body=('\n'.join(lines)+'\n').encode('ascii')
    raw=dest/'unsigned.tmp'
    raw.write_bytes(body)
    signature=subprocess.check_output(['powershell.exe','-NoProfile','-File',str(here/'Sign.ps1'),'-Manifest',str(raw)]).strip()
    if len(base64.b64decode(signature,validate=True))<384:raise ValueError('Signature failed')
    raw.unlink()
    files['Update.txt']=signature+b'\n'+body
    (dest/'Update.txt').write_bytes(files['Update.txt'])
    files['SHA256SUMS.txt']=''.join(sha(d)+'  '+k+'\n' for k,d in files.items()).encode('ascii')
    archive(dest/'YKW3-PC-Builder.zip', files)
    for p in sorted(dest.iterdir()):
        print(p.name,p.stat().st_size,sha(p.read_bytes()))

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('version')
    args.add_argument('dest',type=Path)
    args.add_argument('--kit',type=Path,default=here.parent/'Kit')
    a=args.parse_args()
    build(a.version,a.kit,a.dest)
