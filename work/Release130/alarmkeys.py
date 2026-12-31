from pathlib import Path
import csv
for lg in ('fr','de','it','en','es'):
 idx=Path('../SingleROM/Proof')/lg/'Index' if lg!='fr' else Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr/Index')
 with (idx/'textures.tsv').open(encoding='utf8') as f:
  for a,k in zip(csv.DictReader(f,delimiter='\t'),(idx/'keys.txt').read_text().splitlines(),strict=True):
   if k=='b33c30dd827afcdf' or '/timer_d' in a['name'].lower():
    print(lg,a['name'],k)

