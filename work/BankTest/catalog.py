import struct,collections
def rows(d):
 i=16
 for j in range(struct.unpack_from('<I',d)[0]):
  key,num=struct.unpack_from('<IB',d,i)
  yield key,struct.unpack_from('<'+'I'*num,d,i+4+4*((num+19)//16))
  i+=4+4*((num+19)//16)+4*num
db={}
import mmap,sys,re
sys.path.insert(0,'../../Reconstruction')
from codec import arc_index, expand
for file in ['yw_a.fa','yw_lg_fr.fa']:
 f=open('../langues/fr/extrait/romfs/'+file,'rb')
 m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_COPY)
 a=arc_index(m)
 for k,o,n in a:
  for t in ('qr_config','item_config','item_text_fr','password_config'):
   if '/'+t in k:
    d=m[o:o+n];db[t]=list(rows(d))
    if t=='item_text_fr':txt=d
b=struct.unpack_from('<I',txt,4)[0]
names={v[0]:txt[b+v[5]:].split(b'\0')[0].decode('utf8','replace') for k,v in db['item_text_fr'] if len(v)==14 and v[5]!=4294967295}
items={v[0]:names[v[1]] for k,v in db['item_config'] if len(v)>5 and v[1] in names}
import csv,os,json
from pathlib import Path
from extract import untile
from codec import decode
sys.stdout.reconfigure(encoding='utf-8')
base=Path('../langues/fr')
ix={r['name']:r for r in csv.DictReader(open(base/'analyses/images.tsv',encoding='utf8'),delimiter='\t') if '/item_icon/' in r['name']}
it={v[0]:v for k,v in db['item_config'] if len(v)>6 and v[1] in names}
stock=collections.Counter()
for typ in ['qr_config','password_config']:
 for k,v in db[typ]:
  if k not in [0x674d29ec,0xe1d95b42,0xbe511bfd]:continue
  if v[2] not in it:continue
  # Prototype counts one grant per fixed table record. Some extra rewards
  # are linked to a story event, never set story flags here.
  stock[v[2],int(typ=='password_config'),v[-3]]+=1
def order(key):
 i,source,q=key
 return (0 if i==3326445316 else 1 if it[i][3]==80 else 2, it[i][4],source)
print(len(stock),len(ix))
with open('gifts.dat','wb') as out:
 for j,((item,source,q),n) in enumerate(sorted(stock.items(),key=lambda x:order(x[0]))):
  v=it[item]; x,y=v[12:14]
  title=items[item].replace('\\n',' ').replace('\n',' ').strip().encode()
  assert len(title)<96 and q in [1,10] and x<32 and y<32,(x,y,item)
  out.write(struct.pack('<7I96s',item,source,n,q,v[6],x,y,title))
