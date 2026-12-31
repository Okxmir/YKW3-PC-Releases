from place import *
for k in ['t101i27','t101i29','t401i21','t401i23']:
 for key in a:
  if k in key and 'shp_' in key and 'npcbin' in key:
   print(k,key.split('/')[-1], [struct.unpack('<4f',I(*v[:4])) for kind,v,p in cfgrows(g(key)) if len(v)==4], [struct.unpack('<4i',I(*v)) for kind,v,p in cfgrows(g(key)) if len(v)==4])
