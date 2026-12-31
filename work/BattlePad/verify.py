"""Check actual native cursor positions captured during the single-screen battle replay."""
from pathlib import Path
import sys
expected = [0,4,0,1,4,1,2,3,2,1,0,3,0,1,2,3,2,1,4,1,2,1]
for name in sys.argv[1:]:
    p=Path(__file__).resolve().parents[1]/'essais'/name
    sequence=expected+[2] if name=='PadNav105Check' else expected
    for i,slot in enumerate(sequence,1):
        t,=p.glob(f'n{i}[a-z]*.tsv')
        assert t.with_suffix('.zones').read_text(encoding='utf8').splitlines()[0]=='combat', t
        layers=[row.split('\t') for row in t.read_text(encoding='utf8').splitlines() if row.startswith('1\t')]
        cursor,=[row for row in layers if row[2]=='4e9327c68a97824b' and row[6]=='6' and 33<=float(row[9])-float(row[7])<=35 and 25<=float(row[10])-float(row[8])<=27]
        x,y=map(float,cursor[7:9])
        actual=4 if 51<x<235 else int(x>=235)+2*int(y>100)
        assert actual==slot,(name,t,actual,slot)
    print(name,len(sequence),'cursor positions verified')
    if name=='PadNav105Target':
        assert 'echec bouton' not in (p/'jeu.log').read_text(encoding='utf8',errors='replace')
        assert (p/'confirm.zones').read_text(encoding='utf8').splitlines()[0]=='ciblage'
        print('Target confirmation verified')
    if name.startswith('PadNav105Final') or name=='PadNav105Confirm':
        assert 'echec bouton' not in (p/'jeu.log').read_text(encoding='utf8', errors='replace')
        assert (p/'confirm.zones').read_text(encoding='utf8').splitlines()[0]=='ciblage'
        print('Target confirmation verified')
    if name.startswith('PadNav105Final'):
        from PIL import Image
        samples=[(next(p.glob(f'n{i}[a-z]*.png')),slot) for i,slot in enumerate(expected,1)]
        samples.append((p/'intermediate.png',1))
        for shot,slot in samples:
            with Image.open(shot) as im:
                w,h=im.size
                crop=im.crop((0,0,int(76*w/427),h)).convert('RGB')
                votes=[list(crop.crop((0,int(a*h/240),crop.width,int((a+26)*h/240))).getdata()).count((255,218,25)) for a in range(85,170,27)]
                assert [v>100 for v in votes]==[idx==slot for idx in range(4)], (shot,slot,votes)
        print(name,len(samples),'highlight checks passed, including transition')
