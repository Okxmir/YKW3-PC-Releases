import os,sys,subprocess,tempfile,shutil,time
from pathlib import Path
verify=Path('D:/YoKaiWatch3-1080p/Verifications')
src=verify/'SingleROM/Build Test'
kit=Path(__file__).resolve().parents[1]/'SingleROM/Kit'
with tempfile.TemporaryDirectory(dir=verify,prefix='Storage110-') as name:
    root=Path(name)
    for sub in ('tools','Builder'):
        shutil.copytree(kit/sub,root/sub,ignore=shutil.ignore_patterns('__pycache__'))
    for p in kit.glob('*.dll'):shutil.copyfile(p,root/p.name)
    shutil.copyfile(kit.parents[1]/'Release109/Kit/Builder.exe',root/'Builder.exe')
    cache=root/'Runtime/Downloads'
    cache.mkdir(parents=True)
    for p in (src/'Runtime/Downloads').iterdir():
        if p.is_file():os.link(p,cache/p.name)
    shutil.copytree(src/'Runtime/torch_cu128',root/'Runtime/torch_cu128',copy_function=os.link)
    assets=root/'Assets'
    for p in (src/'Assets').rglob('*'):
        if p.suffix not in ('.yhd','.yhp'):continue
        out=assets/p.relative_to(src/'Assets')
        out.parent.mkdir(parents=True,exist_ok=True)
        if p.suffix=='.yhp':shutil.copyfile(p,out)
        else:os.link(p,out)
    assert len(list(assets.rglob('*.yhd')))==15
    (root/'Data').mkdir()
    shutil.copyfile(src/'Data/fr-textures.json',root/'Data/fr-textures.json')
    work=root/'Data/Work/fr'
    env=dict(os.environ,Y3_WORK=str(work),Y3_PACK=str(assets),Y3_LANGUAGE='fr',Y3_ROM=sys.argv[1])
    cmd=[sys.executable,'-B','-u','-X','utf8','Builder/entry.py','--textures']
    proc=subprocess.Popen(cmd,cwd=root,env=env)
    peak=0
    while proc.poll() is None:
        try:peak=max(peak,sum(f.stat().st_size for f in work.parent.rglob('*') if f.is_file()))
        except FileNotFoundError:pass
        time.sleep(1)
    assert proc.returncode==0
    assert peak>4000000000 and not list(work.parent.glob('*'))
    assert (root/'Data/fr-textures.json').is_file()
    assert (root/'Data/Artwork/fr/Title.png').is_file()
    assert (cache/'torch_cu128.whl').is_file()
    print('PASS temporary bytes released',peak)
    subprocess.run(cmd,cwd=root,env=env,check=True)
    assert not list(work.parent.glob('*'))
    print('PASS repeat setup uses existing packs')
