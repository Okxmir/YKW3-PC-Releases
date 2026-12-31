from pathlib import Path
import struct
from PIL import Image
import sys
catalog=Path('catalog.py').read_text(encoding="utf8")
for lang in ['fr','en','de','it','es']:
 base=Path('../extrait' if lang=='en' else '../langues/'+lang+'/extrait')
 src=catalog[:catalog.index('import csv')].replace("'../langues/fr/extrait/romfs/'","str(base/'romfs')+'/'").replace('_fr.fa','_'+lang+'.fa').replace('text_fr','text_'+lang)
 env=dict(base=base)
 exec(src,env)
 data=bytearray()
 rec=list(struct.iter_unpack('<7I96s',Path('gifts.dat').read_bytes()))
 for r in rec:
  name=env['items'][r[0]].replace('\\n',' ').replace('\n',' ').strip()
  assert name and len(name.encode())<96 and '%' not in name
  data.extend(struct.pack('<7I96s',*r[:7],name.encode()))
 dest=Path('Editions')/lang;dest.mkdir(exist_ok=True,parents=True)
 (dest/'gifts.dat').write_bytes(data)
 print(lang,len(set(r[0]for r in rec)),env['items'][rec[0][0]],max([env['items'][r[0]]for r in rec],key=len))
atlas=Image.open('original.png').convert('RGBA')
icons=Image.new('RGBA',(7*32,25*32))
for j,rec in enumerate(rec):
 x,y=rec[5]*32,rec[6]*32
 sprite=atlas.crop((x,y,x+32,y+32));assert sprite.getbbox(),(j,x,y)
 icons.paste(sprite,(j%7*32,j//7*32))
Path('sprites.rgba').write_bytes(icons.tobytes())
