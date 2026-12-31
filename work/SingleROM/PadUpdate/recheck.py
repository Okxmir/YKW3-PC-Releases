from pathlib import Path
import sys,json,hashlib
root=Path.cwd()
sys.path.insert(0,str(root/'Reconstruction'))
from eu_adjustments import base,verifier
from check_notice import pixels
from cartridges import SPLIT
from deliver import digest
saved=Path(__file__).parent/'Saved'
proof=json.loads((saved/'retouches-eu.json').read_text('utf8'))
split=json.loads((saved/'separation.json').read_text('utf8'))
new=json.loads((Path(__file__).parent/'Stage/Report.json').read_text('utf8'))
for lg in ['en','fr','it','es','de']:
    file=SPLIT/'Langues'/lg/'Enseignes.yhp'
    a=proof[lg]
    assert a['sha256']==new[lg]['previous']
    report=verifier(base(lg),file,a['zones'])
    assert report['sha256']==new[lg]['sha256'] and report['ecarts_hors_zone']==0
    assert a['atlas']==report['atlas'] and a['pixels_dans_les_zones']==report['pixels_dans_les_zones']
    assert pixels(lg,SPLIT)['pack']==report['sha256']
    split['complements'][lg]['octets']+=report['octets']-a['octets']
    a.update(report)
    print(lg,'full overlay',a['zones'],'25 icons verified',flush=True)
split['catalogue_sha256']=digest(root/'Reconstruction/config/Packs.txt')
for name,data in [('retouches-eu.json',proof),('separation.json',split)]:
    path=root/'rapports'/name
    if path.read_bytes()!=(saved/name).read_bytes():raise ValueError('Report changed')
    f=path.with_suffix('.pad-new')
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    f.replace(path)
