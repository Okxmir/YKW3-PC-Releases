"""Only for local trials based on the verified 1.0.6 profile.
Validate the linked HD packs before allowing the stock launcher to see them.
The player build neither ships this helper nor edits any existing receipt.
"""
from pathlib import Path
import json, hashlib, sys, os
base,game,lang=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
assets=game/'Assets'
catalog=json.loads((game/'Builder/catalog.json').read_text('ascii'))
stock=json.loads((base/'Data/fr-textures.json').read_text('ascii'))
record={}
for path,info in catalog.items():
 if not path.startswith(('Common/','Languages/'+lang+'/')) or not path.endswith(('.yhd','.yhp')):continue
 local=assets/path
 stat=local.stat()
 stamp=[stat.st_size,stat.st_mtime_ns]
 if path in stock and local.samefile(base/'Assets'/path):
  assert stock[path][:2]==stamp,path
  record[path]=stock[path]
 else:
  assert path.startswith('Languages/'+lang+'/')
  with local.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
  assert actual==info[1],(path,actual,info)
  record[path]=[*stamp,actual,True]
 if path.endswith('.yhp'):assert record[path][2]==info[1] or record[path][4:]==['cartridge-pad-1']
assert len(record)==16
if lang=='fr':assert record==stock
output=game/'Data'/(lang+'-textures.json')
with output.open('x',encoding='ascii') as f:json.dump(record,f,indent=1)
os.environ.update(Y3_LANGUAGE=lang,Y3_PACK=str(assets),Y3_WORK=str(game/'Data'/'Work'/lang))
sys.path.insert(0,str(game/'Builder'))
sys.argv.append('--textures')
from entry import check
assert check()=='ready','The HD renderer would start again'
print('Confirmed',lang,'HD cache',len(record),'files. No new rendering needed.',flush=True)