from pathlib import Path
import itertools,statistics,sys
for folder in sys.argv[1:]:
 p=Path(folder)
 data=[(int(t[1]),t[2],int(t[3])) for t in (l.split('\t') for l in (p/'ecran.tsv').read_text().splitlines()[1:]) if len(t)==5]
 print(folder, 'failed:',sum(not s for _,_,s in data))
 groups={'in':[],'out':[]}; last=None; gaps=[]
 for i,(time,mode,_) in enumerate(data):
  if mode in ('applications','applications_equipe','pad_motion'):continue
  if mode=='kainet' and (not i or data[i-1][1]!='kainet'):
   j=i-1
   while j>0 and data[j][1]=='pad_motion':j-=1
   groups['in'].append(max(data[k][0]-data[k-1][0] for k in range(j+1,i+1))/1e6)
  if mode=='kainet' and i+1<len(data) and data[i+1][1]!='kainet':
   j=i+1
   while j<len(data)-1 and data[j][1]=='pad_motion':j+=1
   groups['out'].append(max(data[k][0]-data[k-1][0] for k in range(i+1,j+1))/1e6)
 for k,g in groups.items():
  if g:print(k,[round(n,1) for n in g],'median',round(statistics.median(g),1))

