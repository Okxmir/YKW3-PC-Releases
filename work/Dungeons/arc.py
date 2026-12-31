from circle import *
def archive(path,updates,which='yw_a.fa'):
 m,t=openrom(sys.argv[3])
 r=t[which];off=r.offset
 hd=bytearray(m[off:off+72]);cols=struct.unpack_from('<5I',hd,4)
 dirs,hsh,files,names=[bytearray(expand(m[off+j:off+k])) for j,k in zip(cols,cols[1:])]
 all_dirs=list(struct.iter_unpack('<I4H2I',dirs));records=list(struct.iter_unpack('<4I',files))
 idx={bytes(names[n:names.index(0,n)]).decode('cp932'):i for i,(*_,n) in enumerate(all_dirs)}
 lod=collections.defaultdict(dict)
 for key,v in updates.items():
  dn,fn=key.rsplit('/',1);lod[dn+'/'][fn]=v
 pending=bytearray()
 base=r.size-cols[-1]
 for dn,changes in lod.items():
  if dn not in idx:
   parent=dn.rstrip('/').rsplit('/',1)[0]+'/'
   par=idx[parent];pc,si,nc,ff,nf,nm,pn=all_dirs[par]
   new=[crc(dn)]+list(struct.unpack_from('<'+'I'*nc,hsh,si*4))
   all_dirs[par]=(pc,len(hsh)//4,nc+1,ff,nf,nm,pn)
   hsh.extend(I(*sorted(new)))
   idx[dn]=len(all_dirs);all_dirs.append((crc(dn),0,0,0,0,0,len(names)));names+=dn.encode()+b'\0'
  ix=idx[dn];dc,si,nc,ff,nf,nm,nn=all_dirs[ix]
  owned={}
  for code,fn,at,sz in records[ff:ff+nf]:
   k=bytes(names[nm+fn:names.index(0,nm+fn)]).decode('cp932');owned[k]=(code,fn,at,sz)
  for fn,v in changes.items():
   np=owned[fn][1] if fn in owned else len(names)-nm
   if fn not in owned:names+=fn.encode()+b'\0'
   owned[fn]=(crc(fn),np,base+len(pending),len(v));pending+=pad(v)
  if len(owned)==nf:records[ff:ff+nf]=sorted(owned.values())
  else:
   all_dirs[ix]=(dc,si,nc,len(records),len(owned),nm,nn);records.extend(sorted(owned.values()))
 # Flatten live ranges, keeping entries in ascending filename CRC order per folder.
 table=bytearray();dt=bytearray()
 for dc,si,nc,ff,nf,nm,nn in sorted(all_dirs):
  dt+=struct.pack('<I4H2I',dc,si,nc,len(table)//16,nf,nm,nn)
  for record in records[ff:ff+nf]:table+=I(*record)
 entries=(dt,hsh,table,names)
 prefix=bytearray(hd)
 for i,block in enumerate(entries):
  struct.pack_into('<I',prefix,4+i*4,len(prefix));prefix+=raw(block)
 prefix=bytearray(pad(prefix,128))
 struct.pack_into('<IHHII',prefix,20,len(prefix),len(all_dirs),len(hsh)//4,len(table)//16,sum(map(len,entries))+32)
 struct.pack_into('<II',prefix,56,len(all_dirs),len(table)//16)
 out=path/which
 with out.open('xb') as w:
  w.write(prefix)
  for p in range(off+cols[-1],r.end,8*1024*1024):w.write(m[p:min(p+8*1024*1024,r.end)])
  w.write(pending)
 with out.open('rb') as fb:
  with mmap.mmap(fb.fileno(),0,access=mmap.ACCESS_COPY) as data:
   found={k:(p,n)for k,p,n in arc_index(data)}
   original={k:(p,n) for k,p,n in arc_index(memoryview(m)[off:r.end])}
   assert set(found)==set(original)|set(updates)
   for k,v in updates.items():
    p,n=found[k];assert data[p:p+n]==v,k
   for k,(p,n) in original.items():
    if k not in updates:assert found[k]==(p+len(prefix)-cols[-1],n),k
 print('verified',which,len(found),'paths,',len(updates),'imported')
 ((path.parent if path.name=='romfs' else path)/(which+'.index.json')).write_text(json.dumps(found),'utf8')


