from native import *
import shutil
orig=here/'Old/profile/loading.tsv'
needed={(s[1],int(s[2],16)) for line in orig.read_text().splitlines() if (s:=line.split('\t'))[0]=='image'}
for name in ['Prior','Optimized']:
 dest=here/name
 for folder in ('Common','Languages/fr'):
  (dest/folder).mkdir(parents=True)
  for pth in (packs/folder).glob('*.yhd'):
   with pth.open('rb') as f:
    magic,count,sz=struct.unpack('<8sII',f.read(16))
    rows=[r for r in struct.iter_unpack('<QHHHHQII',f.read(count*sz)) if (pth.name,r[0]) in needed]
    if not rows:continue
    with (dest/folder/pth.name).open('xb') as g:
     g.write(struct.pack('<8sII',magic,len(rows),sz));g.write(bytes(len(rows)*sz));table=[]
     for r in rows:
      px=sheets.read(f,r)
      body,flag=(sheets.body(f,r),1) if name=='Prior' else tx.compress(r[:4],r[4],px)
      table.append(struct.pack('<QHHHHQII',*r[:5],g.tell(),len(body),flag));g.write(body)
     g.seek(16);g.write(b''.join(table))
 shutil.copyfile(packs/'Languages/fr/Graphics.yhp',dest/'Languages/fr/Graphics.yhp')
 print(name,sum(f.stat().st_size for f in dest.rglob('*.yhd')))
