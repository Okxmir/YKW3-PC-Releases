from pathlib import Path
import struct,hashlib,zipfile,sys
root=Path(__file__).resolve().parent
trials=root.parent/'essais'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
labels={'en':'hudQA1','fr':'hudfr1','de':'hudde1','es':'hudes1','it':'hudit1','kit':'hudKitFr'}
for lang in sys.argv[1:] or labels:
    trial=trials/labels[lang]
    cases=dict.fromkeys('base back walk1 walk2 walk3 walk4'.split(),'exploration')
    if lang in ('en','kit'):
        cases.update(tab='exploration',stick='exploration',touch='exploration',bicycle='exploration',off='exploration',pad='applications_equipe',mirapo='adaptation')
    else:cases.update(map='carte')
    for name,expected in cases.items():
        lines=(trial/(name+'.zones')).read_text().splitlines()
        assert lines[0]==expected,(lang,name,lines[0])
        with (trial/(name+'.png')).open('rb') as pic:
            size=struct.unpack('>II',pic.read(24)[16:24])
        assert size==(1920,1080),size
        regions={}
        for line in lines[1:]:
            role,*fields=line.split()
            x,y,w,h,button=map(float,fields[4:])
            if expected=='exploration':
                assert 0<=x<x+w<=428.01 and 0<=y<y+h<=240.01,(lang,name,line)
            regions[role]=(x,y,w,h,button)
        if expected!='exploration':continue
        for key,x,y in [('radar',322,79),('recherche',362,79),('yo_kai_pad',402,79),('mirapo',342,119),('velo',382,119)]:
            assert regions[key][:4]==(x-19.5,y-19.5,39,39),(lang,name,key,regions.get(key))
        assert regions['plan'][:2]==(8,142.265)
    log=(trial/'jeu.log').read_text('utf8',errors='ignore')
    assert 'packs: edition='+('fr' if lang=='kit' else lang) in log and 'fatal:' not in log
    print(lang,len(cases),'views verified',size)
for rt in ['sources/clockwork','SingleROM/Host']:
    source=(root.parent/rt/'runtime/src/frontend/sdl.cpp').read_text('utf8')
    for key in ['SDL_SCANCODE_TAB','SDL_GAMEPAD_BUTTON_LEFT_STICK','SDL_GAMEPAD_BUTTON_TOUCHPAD']+['SDL_SCANCODE_F'+str(i) for i in range(5,10)]:assert key not in source,key
    assert 'SDL_SCANCODE_F11' in source and 'SDL_GAMEPAD_BUTTON_RIGHT_STICK' in source
z=Path('D:/YoKaiWatch3-1080p/YKW3-PC-Builder-HUD.zip')
assert sha(z)==Path(str(z)+'.sha256').read_text().split()[0]
with zipfile.ZipFile(z) as pack:
    assert pack.testzip() is None
    for line in pack.read('SHA256SUMS.txt').decode().splitlines():
        digest,name=line.split('  ',1)
        assert hashlib.sha256(pack.read(name)).hexdigest()==digest==sha(root/'Kit'/name)
    print(len(pack.namelist()),'ZIP entries verified')
