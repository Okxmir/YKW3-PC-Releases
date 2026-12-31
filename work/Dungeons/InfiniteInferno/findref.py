from reference import *
def main():
 h,l=(g,b) if sys.argv[4]=='g' else (f,a)
 needles=[I(int(x,16)) if x.startswith('0x') else x.encode()for x in sys.argv[5:]]
 results=collections.defaultdict(list)
 def check(k,d):
  if k.endswith('.xq')and d[:4]==b'XQ32':
   d=b''.join(xparts(d))
  if k.endswith('.pck')and d[:4]==b'XPCK':
   for q,v in unpack(d).items():
    if q.endswith('.xq'):check(k+'/'+q,v)
  for n,s in zip(needles,sys.argv[5:]):
   if n in d:results[s].append(k)
 for k in l:
  if k.endswith(('.xq','.cfg.bin','.pck'))and not k.startswith(('data/map/','data/character/','data/menu/')):check(k,h(k))
 for k,v in results.items():print(k,len(v),' '.join(v[:24]))
if __name__=='__main__':main()
