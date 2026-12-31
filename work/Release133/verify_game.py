from pathlib import Path
import sys
for kind in sys.argv[1:]:
 for lang in ['fr','de','en','it','es']:
    case=Path(kind+'-'+lang)
    log=(case/'jeu.log').read_text(encoding="utf-8",errors="replace")
    assert 'fatal' not in log and 'banque: scripts 4/4' in log and 'banque: fin' in log,case
    assert log.count('banque: retrait')==1 and 'retrait 3 90 -> 91' in log and 'offre 3 reste 116' in log,case
    ref=(case/'one.zones').read_text()
    assert ref.startswith("reponses") and ref.count("reponse ")==5
    for shot,n in [('one',0),('up',4),('idle',4),('back',0),('second',1),('coins',0),('page',0),('secondcoin',1),('retrait',1)]:
        zones=(case/(shot+'.zones')).read_text()
        assert zones==ref,(case,shot,zones)
        t=[r.split('\t') for r in (case/(shot+'.tsv')).read_text().splitlines() if r.startswith('1\t')]
        bg=[r for r in t if r[2]=='bd7d5af9df9c9369']
        assert len(bg)==1,(case,shot,bg)
        mid=lambda r:(float(r[8])+float(r[10]))/2
        y=mid(bg[0])
        assert abs(y-(28+43*n))<0.6,(case,shot,y,n)
        labels=[mid(r) for r in t if r[2] in ('7f8bcf8614a9db55','ea9784a49cce8039')]
        assert min(abs(v-y) for v in labels)<=2,(case,shot,labels,y)
    print(case,'9 frames / stable hit areas, aligned labels, focus, withdrawal OK')

