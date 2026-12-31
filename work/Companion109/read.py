from pathlib import Path
import csv,os,sys
z=Path(__file__).resolve().parent
src=z.parent/'SingleROM'
os.environ['Y3_WORK']=str(src/'Proof/en')
sys.path.insert(0,str(src/'Kit/Builder'))
import codec,numpy as np
for lg in ['en','fr','it','de','es']:
    folder=src/'Proof'/lg if lg!='fr' else Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr')
    if not (folder/'Index/keys.txt').exists():continue
    index=folder/'Index'
    with (index/'textures.tsv').open(encoding='utf8') as f, (folder/'tiles.bin').open('rb') as data:
        for a,k in zip(csv.DictReader(f,delimiter='\t'),(index/'keys.txt').read_text().splitlines()):
            n=a['name']
            if '/attend_d' in n and n.endswith('/000.xi'):
                data.seek(int(a['offset']))
                b=data.read(int(a['size']))
                w,h=int(a['w']),int(a['h']); b=np.frombuffer(b,'u1').reshape(h//8,w//8,-1).transpose(1,0,2).tobytes();assert codec.tex_hash(b)==k,(n,k,codec.tex_hash(b))
                print(lg,k,n)
                codec.decode(b,h,w,int(a['fmt'])).save(z/(n.split('/')[2]+'.png'))
