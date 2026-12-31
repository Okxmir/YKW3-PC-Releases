exec(open('counter.py',encoding='utf8').read().split('def mod')[0])
import hashlib
for lang in ['fr','en','de','it','es']:
 folder=Path('Editions')/lang
 data=list(struct.iter_unpack('<7I96s',(folder/'gifts.dat').read_bytes()))
 other=Path('../extrait' if lang=='en' else '../langues/'+lang+'/extrait')
 fh=open(other/'romfs/yw_a.fa','rb');mm=mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_COPY)
 aa={k:(p,n)for k,p,n in arc_index(mm)}
 files=list((folder/'romfs').rglob('*.xq'))
 assert len(files)==4
 for path in files:
  k=path.relative_to(folder/'romfs').as_posix()
  off,size=aa[k];assert mm[off:off+size]==raw(k)
  x=path.read_bytes();f,l,c,v,s=parts(x)
  labels=list(struct.iter_unpack('<III',l));ops=list(struct.iter_unpack('<4HI',c))
  old=seq(raw(k));new=seq(x)
  for r in struct.iter_unpack('<II6HI',f):
   n=sstr(s,r[0]);by=labels[r[4]:r[4]+r[5]]
   assert all(r[2]<=dest<=r[3] for _,_,dest in by),n
   if n not in ('RunQRInput','RunDownloadOrPassword','RunInputCode'):assert old[n]==new[n];continue
   hs=set(h for _,h,_ in by)
   for j,ct,d,op,_ in ops[r[2]:r[3]]:
    if op in [30,31,33]:assert struct.unpack_from('<I',v,j*8+4)[0] in hs,(n,j)
   assert all(op!=13800 for op,args in new[n])
   stock=[args[1][1] for op,args in new[n] if op==15116]
   rows=[a-200 for a in stock if 200<=a<375]
   icons=[((i>>b)&255)-1 for i in stock if i>=0x1000000 for b in (0,8,16) if i>>b&255]
   assert rows==icons and len(rows)==158 and len(set(data[i][0]for i in rows))==157
   assert all(data[i][-1].strip(b'\0') in s for i in rows)
 print(lang,'4 locations checked, all 158 offers named and matched to atlas')
 mm.close();fh.close()
