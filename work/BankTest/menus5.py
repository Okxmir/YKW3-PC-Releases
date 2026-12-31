exec(open('counter.py',encoding='utf8').read().split('def mod')[0])
lang=sys.argv[1]
folder=Path('Editions')/lang
dicts=__import__('json').loads(Path('labels.json').read_text(encoding='utf8'))
def tr(label):
 if lang=='fr':return label
 return dicts[label]['en de it es'.split().index(lang)]
records=list(struct.iter_unpack('<7I96s',(folder/'gifts.dat').read_bytes()))
idx=list(dict.fromkeys((r[0],r[3]) for r in records))
ids=[next(i for i,r in enumerate(records) if (r[0],r[3])==key) for key in idx]
assert len(ids)==158
menus={'root':[0,('Pièces de bingo-kai','coins'),('Autres pièces et objets','more'),('Blasters T et pass','stones'),('Quitter','end')]}
def pages(key,groups):
 for label,lo,hi in groups:
  for i in range(lo,hi,3):
   line=list(range(i,min(i+3,hi)))
   if hi-lo>3:
    nxt=i+3 if i+3<hi else lo
    line.append((tr('Page suivante')+'  %d/%d'%((i-lo)//3+1,(hi-lo+2)//3),str(nxt)))
   menus[str(i)]=line+[('Retour',key)]
 menus[key]=[(lbl,str(lo)) for lbl,lo,_ in groups]+[('Retour','root')]
pages('coins',[('Couleurs et étoiles',1,12),('Pièces spéciales',12,25),('Pièces de rêve',25,38),('Pièces rares',38,57)])
pages('more',[('Pièces super',57,65),('Pièces ultra et festin',65,74),('Équipement et objets',74,89),('Tickets et objets clés',89,107)])
pages('stones',[('Pierres infinies',107,118),('Fragments et pass',118,128),('Pierres et étiquettes',128,150),('Éclats infinis',150,158)])
assert sorted(n for rows in menus.values() for n in rows if type(n)==int)==list(range(158))
def patch(x,name):
 f,l,c,v,s=map(bytearray,parts(x))
 rows=list(struct.iter_unpack('<II6HI',f))
 i,r=next((i,r)for i,r in enumerate(rows) if sstr(s,r[0])==name)
 main=name=='MainMenu'
 start=r[2]+(0 if main else 4 if name=='RunQRInput' else 2)
 end=start if main else r[3]-(3 if name=='RunQRInput' else 2)
 code=bytearray();marks={};strings={}
 def st(a):
  if a not in strings:strings[a]=len(s);s.extend(a.encode('utf8')+b'\0')
  return strings[a]
 def op(codeid,*args,d=1001):
  code.extend(struct.pack('<4HI',len(v)//8,len(args),d,codeid,0))
  for a in args:
   if isinstance(a,str):t,y=24,st(a)
   elif type(a)==int:t,y=1,a
   else:t,y=a
   v.extend(struct.pack('<II',t,y&0xffffffff))
 def mark(k):
  assert k not in marks
  marks[k]=start+len(code)//12
 R=lambda x:(4,x)
 H=lambda x:(2,x)
 def jmp(k,test=None):
  arg=H(zlib.crc32(('gift_'+k).encode()))
  if test is None:op(31,arg,d=1002)
  else:op(33,arg,R(test),d=1002)
 def query(n,d=2002):op(15116,0x424e4b32,n,d=d)
 if main:
  query(500);jmp('normal',2002)
  op(13135,1);op(20,H(0x23a59b3a))
 query(501)
 def select(count,focus=0):
  op(20,H(0x9873a9d7),0,focus,(3,1084227584),(3,1084227584),count-1,R(2000),count,d=2001)
 for key,lines in menus.items():
  mark(key)
  op(530,len(lines),d=2000)
  for j,row in enumerate(lines):
   if isinstance(row,tuple):op(100,row[0] if "/" in row[0] else tr(row[0]),j,d=2000)
   else:
    rec=records[ids[row]]
    label=rec[-1].strip(b'\0').decode()+(' (×10)' if rec[3]==10 else '')
    query(ids[row])
    op(501,label+'   × %d',R(2002),d=2003)
    op(100,R(2003),j,d=2000)
  query(0x1000000+sum((ids[row]+1)<<(8*j) for j,row in enumerate(lines) if isinstance(row,int)),d=1001)
  select(len(lines))
  for j,row in enumerate(lines):
   if j<len(lines)-1:
    op(130,R(2001),j)
    jmp(key+'next'+str(j),1001)
   if isinstance(row,tuple):jmp(row[1])
   else:
    query(200+ids[row])
    jmp(key,2002)
    op(130,R(2002),1)
    jmp('full'+str(row),1001)
    op(100,tr('Stock épuisé'),d=2003)
    jmp('msg'+str(row))
    mark('full'+str(row))
    op(100,tr('Inventaire plein ou objet déjà reçu'),d=2003)
    mark('msg'+str(row))
    op(530,2,d=2000)
    op(100,R(2003),0,d=2000)
    op(100,tr('Retour'),1,d=2000)
    query(0x1000000,d=1001)
    select(2,1)
    jmp(key)
   if j<len(lines)-1:mark(key+'next'+str(j))
 mark('end')
 query(502)
 if main:
  op(13135,0);op(20,H(0x72f15ac));op(11,0,d=1000)
  mark('normal')
 delta=len(code)//12-(end-start)
 c[start*12:end*12]=code
 labels=list(struct.iter_unpack('<III',l))
 new=[]
 for lab,pos in marks.items():
  title='gift_'+lab;new.append((st(title),zlib.crc32(title.encode()),pos))
 old=labels[r[4]:r[4]+r[5]]
 if main:new.extend((off,h,p+delta) for off,h,p in old)
 assert len(set(q[1] for q in new))==len(new)
 labels=[(off,h,p+delta if j>=r[4]+r[5] else p)for j,(off,h,p) in enumerate(labels)]
 labels[r[4]:r[4]+r[5]]=sorted(new,key=lambda a:a[1])
 l=b''.join(struct.pack('<III',*ls)for ls in labels)
 for z,record in enumerate(rows):
  rr=list(record)
  if z==i:
   rr[3]+=delta;rr[5]=len(new);rr[6]=max(5,rr[6]);rr[7]=max(4,rr[7])
  else:
   if rr[2]>=r[3]:rr[2]+=delta;rr[3]+=delta
   if rr[4]>=r[4]+r[5]:rr[4]+=len(new)-r[5]
  struct.pack_into('<II6HI',f,z*24,*rr)
 out=bytearray(x[:32])
 for i,n in [(8,len(labels)),(12,len(c)//12),(16,len(v)//8)]:struct.pack_into('<H',out,i+2,n)
 for i,b in zip((6,8,12,16,22),(f,l,c,v,s)):
  struct.pack_into('<H',out,i,len(out)//4);out+=struct.pack('<I',len(b)*8)+b+b'\0'*(-len(b)%4)
 assert list(map(bytes,(f,l,c,v,s)))==parts(bytes(out))
 return bytes(out)
for k in a:
 if k in ['seq/map/prog_map_'+z+'.xq' for z in ('t101i27','t401i21','t101i29','t401i23')]:
  tasks=['RunQRInput'] if k.endswith(('27.xq','21.xq')) else ['RunInputCode','RunDownloadOrPassword']
 else:continue
 out=raw(k)
 for t in tasks:out=patch(out,t)
 path=folder/'romfs'/k;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(out)
 print(k,len(out))
