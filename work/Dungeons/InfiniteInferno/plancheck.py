"""Visual diagnostics and coordinates from stock compositor traces."""
from audit import *
from PIL import Image,ImageDraw,ImageFont

def origin(k):
 d=env(k)[k+'_mapenv.bin']
 x,y,w,h=(native(d,p,0,v[0]) for t,v,p in list(cfgrows(d))[5:9])
 return x,y,int(w-x),int(h-y)
def render(k):
 _,vs,faces,groups=phys(k)
 x0,z0=min(int(x) for x,y,z in vs)-33,min(int(z)for x,y,z in vs)-31
 w,h=max(int(x) for x,y,z in vs)-x0+36,max(int(z)for x,y,z in vs)-z0+26
 im=Image.new("RGB",(w,h),'#151c2d')
 d=ImageDraw.Draw(im)
 def pt(p):return round(p[0]-x0),round(p[2]-z0)
 for j in range(0,2):
  for i,t in enumerate(faces):
   a,b,c=(vs[n] for n in t[:3])
   wall=abs((a[0]-b[0])*(c[2]-b[2])-(a[2]-b[2])*(c[0]-b[0]))<0.01
   if j==0 and not wall:d.polygon([pt(a),pt(b),pt(c)],fill=('#315380' if t[3]==3 else '#274878'))
   if j and wall:
    d.line([pt(a),pt(b),pt(c)],fill=('#f26649' if groups[t[4]][0]in {crc(k+'cl.swcl01-'+s) for s in ('','01')} else '#78bfe3'),width=1)
 for x in range(-500,751,50):
  X=x-x0;Y=x-z0
  if 0<X<w:
   d.text((X-8,3),str(x),fill='white')
   for iy in range(20,h,6):d.point((X,iy),fill='#58749b')
  if 0<Y<h:
   d.text((0,Y-6),str(x),fill='white')
   for ix in range(20,w,7):d.point((ix,Y),fill='#58749b')
 def mark(p,c,s):
  x,y=pt(p);d.ellipse((x-3,y-3,x+3,y+3),fill=c,outline='black')
  if s:d.text((x+4,y-8),s,fill=c,stroke_width=1,stroke_fill='#0d1426')
 pts=pos(k)
 for ty,n,o in jump_points(k):
  if crc(n) not in pts:continue
  if ty=='MAP_JUMP':
   dest=o['MapID']
   suffix=n.rsplit('_',1)[1]
   mark(pts[crc(n)],'#d3ff56' if dest==k else '#ffcf51',suffix if dest==k else '>'+dest[-2:]+('-'+suffix if len(suffix)==2 else ''))
  elif ty=='MAP_EVENT':mark(pts[crc(n)],'#fa675c','!')
 # The field object is keyed by its instance ID. The fifth field is
 # the separate reward ID and cannot be looked up in the position table.
 chests={r[0] for r in rows(cfg2(k,'oneplace_0.01h'),0x99a3777b)}
 for num,p in locations(cfg2(k,'oneplace_pos_0.01f'),0x4ee9d598):
  if num in AREAS:mark(p,'#ff577d','BOSS')
  elif num in chests:mark(p,'#d491f5','C')
 if k!=FLOORS[7]:
  for num,p in locations(cfg2(k,'enc_pos'),0x9961dace):mark(p,'#f3a5de','')
 im.save(LOCAL/('plan-'+k+'.png'))
if __name__=='__main__':
 for k in FLOORS:render(k)
