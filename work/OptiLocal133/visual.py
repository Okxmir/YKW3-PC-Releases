from PIL import Image
import numpy as np
from pathlib import Path
for label in ['5','9']:
 for shot in ['scene','world','bottom','menu']:
  def im(name):
    return np.array(Image.open(Path(name+label)/(shot+'.png')).convert('RGB')).astype(np.int16)
  a=im('Base');b=im('Test')
  # Fixed scenery, outside the clock, character animation, scrolling tips and interactive overlays.
  r=np.s_[90:640,20:410] if shot in ['scene','world'] else np.s_[100:630,50:380]
  print(label,shot,a.shape,np.mean(np.all(a[r]==b[r],axis=2)),np.abs(a[r]-b[r]).max())

