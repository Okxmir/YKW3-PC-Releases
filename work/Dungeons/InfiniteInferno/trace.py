from reference import *
def readtargets(name,slot):
 folder=LOCAL/('Slot'+slot);idx=json.loads((folder/'yw_a.fa.index.json').read_text())
 rr=[tuple(map(int,t.split())) for t in (LOCAL/name/'reads.log').read_text().splitlines() if t.strip() and len(t.split())==2]
 base=next(x for x,n in rr if x>3500000000 and n==72 and x<5000000000)
 found={p+base:k for k,(p,n)in idx.items()}
 return [found[x] for x,y in rr if x in found]
if __name__=='__main__':
 for k in readtargets(*sys.argv[4:6]):
  if len(sys.argv)==6 or re.search(sys.argv[6],k):print(k)
