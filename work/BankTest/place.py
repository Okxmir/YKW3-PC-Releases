exec(open('counter.py').read().split('def mod')[0])
src=Path('../Dungeons/circle.py').read_text(encoding="utf-8")
g=raw
exec(src[src.index('from inventaire'):src.index('a,f=loadrom')]+src[src.index('def pack('):src.index('def rebuild(')])
if __name__=='__main__':
 for k in ['t101i27','t101i29','t401i21','t401i23']:
  u=pack(g,k);print(k,list(u)[:18])
  d=u[k+'_layout.bin']
  print([(hex(v[0]),struct.unpack('<4f',I(*v[1:5])))for kind,v,p in cfgrows(d) if len(v)==5][:7])
  print([s for s in re.findall(b'[a-zA-Z0-9_]{5,}',unpack(g('data/map/'+k+'/mapenv.pck'))[k+'_funcpt.bin']) if b'PS_' in s][:5])
