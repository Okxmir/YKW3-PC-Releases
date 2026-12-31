import re,csv
from pathlib import Path
w=Path(__file__).parent.parent
def index(lg):
 root=w/'langues'/lg
 atlas=w if lg=='en' else root
 with (atlas/'analyses/textures.tsv').open(encoding='utf-8') as f,(root/'identifiants.tsv').open() as key:
  for row,k in zip(csv.DictReader(f,delimiter='\t'),key,strict=True):
   _,raw,h=k.strip().split()
   assert row['hash']==raw
   if row['level']=='0' and row['name'].startswith('data/menu/'):
    yield row['name'][10:].replace('_'+lg+'.xa','.xa'),h,row
if __name__=='__main__':
 for n,h,row in index('en'):
  if (re.match('mm_.*_d[0-9]+.xa/000.xi',n) or h in '985b090c2f3d5cfd 20b727ba8e026e28 e2569aa07e530da4 d9c428190841ad8c 2c029b73bf8a641e') and ('_en' in row['archive'] or not n.startswith('mm_')):print(n,h)
