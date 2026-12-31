from reference import *
def seqs():
 for k in b:
  if k.startswith('seq/phs/')and 'trigger'in k:
   name='data/res/phs/'+k.split('/')[-1].split('_')[0]+'/'+k.rsplit('/',1)[1][:-3]+'.cfg.bin'
   if name in b:yield name,rows(g(name),0x2157df17),seq(g(k))
  if k.startswith('data/res/map/')and k.endswith('.pck')and not k.endswith('npc.pck'):
   u=unpack(g(k))
   for q,v in u.items():
    if 'trigger'in q and q.endswith('.cfg.bin'):
     xq=q.replace('_trigger','').replace('.cfg.bin','.xq')
     if xq in u:yield q,rows(v,0x2157df17),seq(u[xq])
if __name__=='__main__':
 types=collections.Counter();ops=collections.Counter();examples=collections.defaultdict(list)
 for q,r,s in seqs():
  for v in r:
   n=next((x for x in s if x.endswith('Map'+str(v[-1]))or x.endswith('Phase'+str(v[-1]))or x.endswith('Quest'+str(v[-1]))),'')
   if v[1]in groups3:types[v[0]]+=1;examples[v[0]].append((q,n,hex(v[1]),s.get(n)))
   if n and any(o==13612 for o,m in s[n]):ops[v[0]]+=1;examples['battle'].append((q,n,v[0],s[n]))
 print('types',types,'ops',ops)
 for i,j in examples.items():
  print(i,str(min(j,key=lambda x:len(str(x))))[:250])
  if i=='battle':
   print(str(sorted([z for z in j if z[2]in [38,17]],key=lambda z:len(str(z)))[:2])[:350])
