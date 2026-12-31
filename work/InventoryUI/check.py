"""Validate the real single-screen draws, game hit maps and package."""
from pathlib import Path
import struct,hashlib,zipfile,sys
root=Path(__file__).resolve().parent
trials=root.parent/'essais'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
labels={'en':'bagEn3','fr':'bagfrKitFull','de':'bagdeVerified','es':'bagesVerified','it':'bagitVerified'}
for lang in sys.argv[1:] or labels:
    trial=trials/labels[lang]
    cases=dict.fromkeys('bag next sort back items orbs equip equipBack keys page'.split(),'inventaire')
    cases.update(use='inventaire_cible',equipUse='inventaire_equipement',equipNext='inventaire_equipement',close='applications_equipe')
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
            if name!='close':
                assert 0<=x<x+w<=428.01 and 0<=y<y+h<=240.01,(lang,name,line)
            regions[role]=(x,y,w,h,button)
        if name=='close':continue
        assert regions['retour'][4]==2 and regions['choisir'][4]==1
        if expected=='inventaire':
            assert regions['objets'][0]>=204 and regions['objets'][1]+regions['objets'][3]<202
            assert regions['gauche'][4]==512 and regions['droite'][4]==256
        if expected=='inventaire_cible':assert regions['destinataire'][0]>=204
        if expected=='inventaire_equipement':assert regions['equiper'][0]>220
    log=(trial/'jeu.log').read_text('utf8',errors='ignore')
    assert 'packs: edition='+lang in log and 'fatal:' not in log
    print(lang,len(cases),'views verified',size)
z=Path('D:/YoKaiWatch3-1080p/YKW3-PC-Builder-Inventory.zip')
assert sha(z)==Path(str(z)+'.sha256').read_text().split()[0]
with zipfile.ZipFile(z) as pack:
    assert pack.testzip() is None
    for line in pack.read('SHA256SUMS.txt').decode().splitlines():
        digest,name=line.split('  ',1)
        assert hashlib.sha256(pack.read(name)).hexdigest()==digest==sha(root/'Kit'/name)
    print(len(pack.namelist()),'ZIP entries verified')
