"""Verify the exact signed distribution before creating a release draft."""
import base64, hashlib, subprocess, sys, zipfile
from pathlib import Path
from release import group, here, sha

def require(test, detail):
    if not test: raise ValueError(detail)

def verify(version, folder):
    kit=here.parent/'Kit'
    manifest=(folder/'Update.txt').read_bytes()
    signature,body=manifest.split(b'\n',1)
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        row=Path(t)/'check.txt'
        row.write_bytes(body)
        expected=subprocess.check_output(['powershell.exe','-NoProfile','-File',str(here/'Sign.ps1'),'-Manifest',str(row)]).strip()
    require(signature==expected and len(base64.b64decode(signature,validate=True))==384,'Signature mismatch')
    lines=body.decode('ascii').splitlines()
    require(lines[0]=='YKW3-UPDATE-1 '+version,'Version mismatch')
    allowed=(here/'Files.txt').read_text('ascii').splitlines()
    entries={k:(kit/k).read_bytes() for k in sorted(allowed)}
    require(lines[4:]==[f'{group(k)} {sha(d)} {k}' for k,d in entries.items()],'Kit changed since signing')
    def compare(path,files):
        with zipfile.ZipFile(path) as z:
            require(sorted(z.namelist())==sorted(files) and all(z.read(k)==d for k,d in files.items()),str(path))
    for part,line in zip(('Launcher','Engine','Tools'),lines[1:4]):
        pack=folder/(part+'.zip')
        require(line==f'{part} {pack.stat().st_size} {sha(pack.read_bytes())}',part)
        compare(pack,{k:d for k,d in entries.items() if group(k)==part})
    entries['Update.txt']=manifest
    entries['SHA256SUMS.txt']=''.join(sha(d)+'  '+k+'\n' for k,d in entries.items()).encode('ascii')
    compare(folder/'YKW3-PC-Builder.zip',entries)

if __name__=='__main__':verify(sys.argv[1],Path(sys.argv[2]))
