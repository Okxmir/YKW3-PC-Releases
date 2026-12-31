from pathlib import Path
import csv,collections
db=collections.defaultdict(list)
for lg in ('fr','de','it','en','es'):
 idx=Path('../SingleROM/Proof')/lg/'Index' if lg!='fr' else Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr/Index')
 with (idx/'textures.tsv').open(encoding='utf8') as f:
  for a,k in zip(csv.DictReader(f,delimiter='\t'),(idx/'keys.txt').read_text().splitlines(),strict=True):
   if '/rafting' in a['name'] or '/pause_' in a['name'] or k=='444af7ba29aa8fbc':
    n=a['name'].replace(lg+'/','').replace('_'+lg+'.','.')
    db[n].append(k)
for n,ids in db.items():print(n,*dict.fromkeys(ids))

