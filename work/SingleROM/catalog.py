from pathlib import Path
import json
builder=Path(__file__).parent/'Kit/Builder'
names=json.loads((builder/'schedule.json').read_text('utf8'))['names']
catalog={}
for k,v in json.loads(Path('rapports/separation.json').read_text('utf8'))['communs'].items():
 n=names[k[:-4]]+'.yhd' if k.endswith('.yhd') else k
 catalog['Common/'+n]=[v['octets'],v['sha256']]
for line in Path('Reconstruction/config/Packs.txt').read_text('utf8').splitlines():
 lg,n,size,sha=line.split('\t')
 n={'Traduction.yhd':'Translation.yhd','Enseignes.yhp':'Graphics.yhp'}.get(n,n)
 catalog[f'Languages/{lg}/{n}']=[int(size),sha]
assert len(catalog)==57
(builder/'catalog.json').write_text(json.dumps(catalog,indent=1,sort_keys=True),encoding='ascii')
print(sum(x[0] for k,x in catalog.items() if k.startswith(('Common/','Languages/fr/')))/2**30)
