"""Check captures from the single-screen game and the extracted kit."""
from pathlib import Path
import struct,hashlib,zipfile,sys
root=Path(__file__).resolve().parent
trials=root.parent/'essais'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
cases={
 'telemiroir':'mirror mirror2 mirror3',
 'quetes':'quests quests2 quests3',
 'spots':'spots spots2',
 'meteo':'weather weather2',
 'tresors':'treasure maps treasure2 loot',
 'applications_equipe':'back end'}
for run in sys.argv[1:]:
    trial=trials/run
    count=0
    for expected,views in cases.items():
        for name in views.split():
            if (trial/('feuille_'+name+'.zones')).is_file():name='feuille_'+name
            lines=(trial/(name+'.zones')).read_text().splitlines()
            assert lines[0]==expected,(run,name,expected,lines[0])
            with (trial/(name+'.png')).open('rb') as pic:
                size=struct.unpack('>II',pic.read(24)[16:24])
            assert size==(1920,1080),size
            count+=1
            if expected=='applications_equipe':continue
            buttons=set()
            for line in lines[1:]:
                role,*fields=line.split()
                x,y,w,h,button=map(float,fields[4:])
                assert 0<=x<x+w<=428.01 and 0<=y<y+h<=240.01,(run,name,line)
                assert role not in ('menu_complet','element'),line
                if button in (1,2,1024,2048):
                    assert y>=204,line
                elif x<225:assert y>=176,line
                else: assert y+h<202,line
                buttons.add(int(button))
            assert 2 in buttons,(run,name)
            if expected in ('telemiroir','quetes','spots'):assert {256,512}<=buttons,(run,name)
            if expected in ('meteo','quetes'):assert 1024 in buttons,(run,name)
            if expected in ('telemiroir','quetes'):assert 1 in buttons,(run,name)
    log=(trial/'jeu.log').read_text('utf8',errors='ignore')
    assert 'packs: edition=' in log and 'fatal:' not in log
    print(run,count,'views verified',size)
z=Path('D:/YoKaiWatch3-1080p/YKW3-PC-Builder-Menus.zip')
if z.is_file():
    assert sha(z)==Path(str(z)+'.sha256').read_text().split()[0]
    with zipfile.ZipFile(z) as pack:
        assert pack.testzip() is None
        for line in pack.read('SHA256SUMS.txt').decode().splitlines():
            digest,name=line.split('  ',1)
            assert hashlib.sha256(pack.read(name)).hexdigest()==digest==sha(root/'Kit'/name)
        print(len(pack.namelist()),'ZIP entries verified')
