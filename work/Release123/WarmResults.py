from pathlib import Path
import itertools,statistics
for d in ['../Release122/PadVerified','Solo','Warm123']:
 rows=[(int(l[1]),l[2]) for l in [x.split('\t') for x in Path(d,'ecran.tsv').read_text().splitlines()[1:] if x.count('\t')==4]]
 out=[]
 for i,(time,mode) in enumerate(rows):
  if mode not in ['inventaire','quetes','aide','medallium'] or not i or rows[i-1][1]==mode:continue
  j=i-1
  while rows[j][1]=='pad_motion':j-=1
  if rows[j][1]!='applications_equipe':continue
  k=i+1
  while k<len(rows) and rows[k][1]==mode:k+=1
  if k>=len(rows):break
  last=k-1
  while k<len(rows) and rows[k][1]=='pad_motion':k+=1
  if k>=len(rows):break
  def peak(a,b):return round(max(rows[z][0]-rows[z-1][0] for z in range(a+1,b+1))/1e6,1)
  out.append((mode,peak(j,i),peak(last,k)))
  if len(out)==4:break
 print(d,out)
