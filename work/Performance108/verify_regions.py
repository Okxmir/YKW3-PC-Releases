"""Verify that the optimized cartridge regions reconstruct each signed installed file."""
import gzip, struct, hashlib, sys, json, re
from pathlib import Path
resources, layouts = map(Path, sys.argv[1:3])
entries = re.findall(r'\{"(\w+\.fa)", "(\w+)", (\d+), (\d+), (\d+), (\d+)\}',layouts.read_text())
assert len(entries)==6
for lang,rom in zip(['en','fr','de','it','es'],sys.argv[3:],strict=True):
    report=json.loads((resources/(lang+'.json')).read_bytes())
    with open(rom,'rb') as f:
        for key,meta in [('common',report['shared_patch']),(lang,report['language_patch'])]:
            name='yw_a.fa' if key=='common' else 'yw_lg_'+key+'.fa'
            row,=[r for r in entries if r[0]==name]
            source,size,head,start=map(int,row[2:])
            assert source==meta['source_size'] and size==meta['size'] and row[1]==meta['hash']
            raw=gzip.decompress((resources/(key+'.gz')).read_bytes())
            view=memoryview(raw)
            sha=hashlib.sha256(view[60:60+head])
            base=meta['offset']
            f.seek(base+start)
            todo=source-start
            while todo:
                part=f.read(min(todo,4<<20))
                assert part
                sha.update(part)
                todo-=len(part)
            cursor=60+head+12
            length=head+source-start
            while True:
                op,=struct.unpack_from('<i',raw,cursor)
                cursor+=4
                if op==0:break
                if op<0:
                    pos,=struct.unpack_from('<q',raw,cursor)
                    cursor+=8
                    f.seek(base+pos)
                    sha.update(f.read(-op))
                else:
                    sha.update(view[cursor:cursor+op])
                    cursor+=op
                length+=abs(op)
            assert sha.hexdigest()==row[1] and length==size
            print(lang,name,'identical',length)
