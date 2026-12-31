from pathlib import Path
import json,struct,hashlib,sys
root=Path('work/SingleROM')
store=root/'Kit/Builder'
p=Path('work/langues/separes')
data=json.loads(Path('work/analyses/mobiclip.json').read_text('utf8'))
for lg in ['fr','de','it','es']:data.update(json.loads(Path(f'work/langues/{lg}/analyses/mobiclip.json').read_text('utf8')))
for name,a in data.items():
 d=p/'Langues'/name[-2:]if name.startswith('yw3_evop_0103_')else p/'Commun'
 variants=d/(name+'.yvc')
 a['variants']=[]
 if variants.exists():
  with variants.open('rb') as f:
   sig,n,size=struct.unpack('<8sII',f.read(16))
   assert sig==b'YWHDVC02' and size==48
   for _ in range(n):
    y,u,v,off,m,i,j,crc=struct.unpack('<QQQQIIII',f.read(size))
    a['variants'].append([y,u,v,i,j])
 print(name,a['height'],len(a['variants']))
(store/'video.json').write_text(json.dumps(data,separators=(',',':')),encoding='ascii')
