from pathlib import Path
import tempfile,os,sys,subprocess,shutil
base=Path('D:/YoKaiWatch3-1080p/Verifications')
src=base/'SingleROM/Build Test/Runtime'
kit=Path(__file__).resolve().parents[1]/'SingleROM/Kit'
with tempfile.TemporaryDirectory(dir=base,prefix='Archive110-') as name:
    root=Path(name)
    shutil.copytree(kit/'Builder',root/'Builder',ignore=shutil.ignore_patterns('__pycache__'))
    rt=root/'Runtime'
    cache=rt/'Downloads'
    cache.mkdir(parents=True)
    for p in (src/'Downloads').iterdir():
        if p.is_file() and p.name!='filelock.whl':os.link(p,cache/p.name)
    (rt/'torch_cu128').mkdir()
    shutil.copyfile(src/'torch_cu128/.torch_cu128.ready',rt/'torch_cu128/.torch_cu128.ready')
    for p in ('torch','torchgen','functorch'):
        if (src/'torch_cu128'/p).exists():
            shutil.copytree(src/'torch_cu128'/p,rt/'torch_cu128'/p,copy_function=os.link)
    subprocess.run([sys.executable,'-B','-c','from bootstrap import setup; setup(True); import filelock; print(filelock.__file__)'],cwd=root/'Builder',check=True)
    assert not (cache/'filelock.whl').exists()
    assert (rt/'Packages/.filelock.ready').read_text()==__import__('hashlib').sha256((src/'Downloads/filelock.whl').read_bytes()).hexdigest()
    assert (rt/'Packages/filelock/__init__.py').is_file()
    assert (cache/'model.zip').is_file() and (cache/'torch_cu128.whl').is_file()
    print('PASS new archive discarded, installed files verified, old archives retained')
