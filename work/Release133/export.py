from pathlib import Path
import os,sys,struct
from compression import zstd
out=Path.cwd()
os.chdir('../BankTest')
t=Path('menus5.py').read_text(encoding="utf8")
t=t.replace('for key,lines in menus.items():','for page,(key,lines) in enumerate(menus.items()):').replace('  select(len(lines))','  query(600+page,d=2004)\n  select(len(lines),R(2004))').replace('rr[7]=max(4','rr[7]=max(5').replace('1084227584','0').replace("folder=Path('Editions')/lang","folder=out/'Edits'/lang").replace("(folder/'gifts.dat')","(Path('Editions')/lang/'gifts.dat')")
def emit(b):
 return '{\n'+',\n'.join(','.join(str(v) for v in b[i:i+48]) for i in range(0,len(b),48))+'\n};\n'
with (out/'patches.inc').open('w',encoding='utf8') as fp:
 fp.write('static const unsigned char images[]='+emit(zstd.compress(Path("sprites.rgba").read_bytes(),level=12)))
 rows=[]
 for lang in ['en','fr','de','it','es']:
  sys.argv=['menus',lang]
  d=dict(out=out)
  exec(t,d)
  info=b''.join(struct.pack('<7I',*r[:7])+bytes(96) for r in d['records'])
  if lang=='en':
   ref=info
   fp.write('static const unsigned char records[]='+emit(zstd.compress(info)))
  assert info==ref
  for p in sorted((out/'Edits'/lang/'romfs'/'seq'/'map').glob('*.xq')):
   k='seq/map/'+p.name
   b=d['raw'](k)
   x=p.read_bytes()
   name='payload'+str(len(rows))
   dictionary=zstd.ZstdDict(b,is_raw=True)
   patch=zstd.compress(x,level=10,zstd_dict=dictionary)
   assert zstd.decompress(patch,zstd_dict=dictionary)==x
   fp.write('static const unsigned char '+name+'[]='+emit(patch))
   rows.append('{"%s",%s,sizeof(%s),%d,%d,0x%08xu}'%(k,name,name,len(x),len(b),d['zlib'].crc32(b)))
 assert len(rows)==20
 fp.write('static const Edit edits[]={\n'+',\n'.join(rows)+'\n};\n')

