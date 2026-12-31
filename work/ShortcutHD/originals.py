# Diagnostic export of the original texture sheets, without resampling
from pathlib import Path
import sys,os,csv
out=Path(__file__).parent
base=out.parent
os.environ['Y3_WORK']=str(out)
sys.path.insert(0,str(base/'Release117/Kit/Builder'))
from unpack import open_image
for lg in ['fr','en','de','it','es']:
    root=base/'langues'/lg if lg!='en' else base
    with (root/'tuiles.bin').open('rb') as f,(root/'analyses/textures.tsv').open(encoding='utf8') as index:
        for r in csv.DictReader(index,delimiter='\t'):
            if r['level']=='0' and r['name'] in (f'data/menu/mm_icon_{lg}.xa/004.xi',f'data/menu/mm_icon_{lg}.xa/008.xi'):
                for key in ('w','h','fmt','offset','size'):r[key]=int(r[key])
                image=open_image(f,r)
                print(lg,r['name'],r['hash'])
                image.save(out/f"native-{lg}-{r['w']}.png")
                (out/f"native-{lg}-{r['w']}.rgba").write_bytes(image.tobytes())
