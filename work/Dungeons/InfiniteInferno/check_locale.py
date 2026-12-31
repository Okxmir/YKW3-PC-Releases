from scenes import *
from guardians import *
def verify():
 e=world(FLOORS);l=localized(FLOORS);include_bosses(e,l,story="arena")
 head=namesfile(LANG)
 placed=places(lambda _:l[placefile(LANG)])
 names=byid(l[head],0x2240ea93)
 labels=[rdstr(strings(l[head]),names[n][5])for n in CAPTIONS]
 assert all(q and q!='-' for q in labels)
 stem=mapfile(zone,zone+'_npc_text_')
 signs={stem+s+'_'+LANG+'.cfg.bin' for s in 'abc'}
 assert signs=={p for p in set(l)-set(target_lang) if p.startswith(stem)}
 assert all(p.startswith('data/txt/ev/'+LANG+'/ev86_') for p in set(l)-set(target_lang)-signs)
 for hero,orig in [('a','g'),('b','h'),('c','g')]:
  assert l[stem+hero+'_'+LANG+'.cfg.bin']==source_text(stem+orig+'_'+OLD+'.cfg.bin')
  assert e[stem+'map_'+hero+'.cfg.bin']==f(stem+'map_'+orig+'.cfg.bin')
 cnt=0
 for n in EVENTS:
  name=tag(n)
  text=l['data/txt/ev/'+LANG+'/'+name+'_'+LANG+'.cfg.bin']
  mp=e['data/txt/ev/'+name+'_map.cfg.bin']
  def order(d,k):return [(*v[:2],v[3]) for v in rows(d,k)]
  assert order(mp,0xfb358aa1)==order(text,0x49f47e89)
  for v in rows(text,0x49f47e89):
   line=rdstr(strings(text),v[2]);assert line and chr(65533)not in line
   cnt+=1
 import hashlib
 print('Events',len(EVENTS),'Variants',cnt,'Common',hashlib.sha256(b''.join(e[k]for k in sorted(e))).hexdigest()[:16])
 print(LANG,placed[crc(zone)],'/',placed[crc(FLOORS[-1])],', '.join(labels))
if __name__=='__main__':verify()
