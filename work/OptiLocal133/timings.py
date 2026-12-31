import numpy as np,sys
from pathlib import Path
for label in sys.argv[1:]:
 values=[]
 for k in ['Reference','Optimized']:
  path=Path(label+'-'+k)
  a=np.loadtxt(path/'batches.tsv',dtype=np.int64)
  a=a[(a[:,1]==31)&(a[:,2]>=51000)&(a[:,2]<52000)]
  ms=a[:,5]/1e6
  values.append(ms)
  print(path,len(ms),'median, p95, mean in ms',np.round([np.median(ms),np.percentile(ms,95),np.mean(ms)],3))
 print('median change %',round((np.median(values[1])/np.median(values[0])-1)*100,1))
