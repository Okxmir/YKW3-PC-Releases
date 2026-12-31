"""Local update rehearsal. Never invoke the public signer or upload a package."""
from pathlib import Path
import sys

updates, old, new, engine, feed = map(Path, sys.argv[1:])
sys.path.insert(0, str(updates))
from release import archive, group, sha

files = (updates/'Files.txt').read_text('ascii').splitlines()
before = {n:(old/n).read_bytes() for n in files}
after = dict(before)
for n in ('Launcher.exe','Builder.exe'):
    after[n] = (new/n).read_bytes()
after['Engine.exe'] = engine.read_bytes()
assert {n for n in files if before[n]!=after[n]} == {'Launcher.exe','Builder.exe','Engine.exe'}
assert before['Launcher.exe']==before['Builder.exe'] and after['Launcher.exe']==after['Builder.exe']
for version, content in [('1.0.6',before),('1.0.7',after)]:
    directory = feed/('v'+version)
    directory.mkdir(parents=True,exist_ok=False)
    lines = ['YKW3-UPDATE-1 '+version]
    for kind in ('Launcher','Engine','Tools'):
        dst = directory/(kind+'.zip')
        archive(dst,{n:data for n,data in content.items() if group(n)==kind})
        assert 0<dst.stat().st_size<=32*1024**2
        lines.append(f'{kind} {dst.stat().st_size} {sha(dst.read_bytes())}')
    lines.extend(f'{group(n)} {sha(content[n])} {n}' for n in sorted(files))
    (directory/'manifest.body').write_text('\n'.join(lines)+'\n',encoding='ascii',newline='\n')
    print(version,lines[1].split()[1],lines[2].split()[1])
