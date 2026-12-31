from pathlib import Path
import itertools
root=Path(__file__).resolve().parents[1]/'essais'
for lang in ('FR','EN'):
    folder=root/('BingoFinal'+lang)
    for shot in ('coin','description','page','first','confirm','turn','award'):
        mode,*zones=(folder/(shot+'.zones')).read_text().splitlines()
        assert (folder/(shot+'.png')).stat().st_size>10000
        if shot=='confirm':
            assert mode=='confirmation' and any(x.startswith('oui ') for x in zones)
        elif shot=='turn':
            assert mode=='roue' and not zones
        elif shot=='award':
            assert mode=='lot' and len(zones)==1 and zones[0].startswith('recevoir ') and zones[0].endswith(' 1')
        else:
            assert mode=='pieces'
            rects={z.split()[0]:list(map(float,z.split()[5:9])) for z in zones}
            assert {'pieces','famille','changer','retour','choisir','tickets','titre'}==rects.keys()
            for x,y,w,h in rects.values():
                assert 0<=x<x+w<=428 and 0<=y<y+h<=240
            for (x,y,w,h),(u,v,a,b) in itertools.combinations(rects.values(),2):
                assert min(x+w,u+a)-max(x,u)<.01 or min(y+h,v+b)-max(y,v)<.01
    print(lang, 'selection, description, arrows, confirmation, draw and reward OK')
