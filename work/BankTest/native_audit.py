exec(open("counter.py",encoding="utf8").read().split("def mod")[0])
base=Path('NatifData/00040000001d6900/romfs')
for path in base.rglob('*.xq'):
 k=path.relative_to(base).as_posix()
 x=path.read_bytes();f,l,c,v,s=parts(x)
 labels=list(struct.iter_unpack('<III',l));ops=list(struct.iter_unpack('<4HI',c))
 old=seq(raw(k));new=seq(x)
 for r in struct.iter_unpack('<II6HI',f):
  n=sstr(s,r[0]);by=labels[r[4]:r[4]+r[5]]
  assert all(r[2]<=dest<=r[3] for _,_,dest in by),n
  if old[n]==new[n]:continue
  assert n in ('RunQRInput','MainMenu','RunDownloadOrPassword','RunInputCode'),n
  hs=set(h for _,h,_ in by)
  for j,ct,d,op,_ in ops[r[2]:r[3]]:
   if op in [30,31,33]:
    assert struct.unpack_from('<I',v,j*8+4)[0] in hs,(n,j)
  if n=='MainMenu':assert new[n][-len(old[n]):]==old[n]
  else:assert all(op!=13800 for op,args in new[n])
  assert sum(op==15116 and 200<=args[1][1]<375 for op,args in new[n])==158
  print(k,n,'OK')

