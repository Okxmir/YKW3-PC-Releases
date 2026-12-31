from pathlib import Path
import statistics as stat,itertools
def read(folder):
 rows=[]
 for line in (Path(folder)/"ecran.tsv").read_text().splitlines()[1:]:
  if line.count('\t')!=4:continue
  t,s,m,success,extra=line.split('\t')
  if m=='applications':m='applications_equipe'
  rows.append((int(s),m))
 batches=[(k,[t for t,m in g]) for k,g in itertools.groupby(rows,key=lambda a:a[1])]
 return [(k,g) for k,g in batches if k!='pad_motion'],batches
for d in ['KaiVerified','PadVerified','RedVerified']:
 if not Path(d).exists():continue
 orig,_=read('../Release122/'+d); new,allnew=read(d)
 print(d,len(orig),len(new))
 print([k for k,g in allnew][-15:])
 for direction in ['open','close']:
  obs=[]
  for i,(k,t) in enumerate(allnew[1:-1],1):
   if k!='pad_motion':continue
   a,p=allnew[i-1];b,q=allnew[i+1]
   if ('open' if a=='applications_equipe' else 'close' if b=='applications_equipe' else '-')!=direction:continue
   ix=sum(s!='pad_motion' for s,_ in allnew[:i])
   if ix>=len(orig) or orig[ix-1][0]!=a or orig[ix][0]!=b:continue
   frame=[p[-1]]+t+[q[0]]
   obs.append(((orig[ix][1][0]-orig[ix-1][1][-1])/1e6,max(y-x for x,y in zip(frame,frame[1:]))/1e6))
  if obs:print(direction,len(obs),'median biggest gap before/after (ms):',*(round(stat.median(m),1) for m in zip(*obs)),'worst after',round(max(o[1] for o in obs),1))

