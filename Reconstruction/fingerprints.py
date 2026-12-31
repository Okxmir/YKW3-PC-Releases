"""Check the order of tiles by comparing several provisions with true F10 catches."""
from extract import *
from test_folders import emplacement
import sys

def variants(raw,w,h):
    tiles=np.frombuffer(raw,'u1').reshape(h//8,w//8,-1)
    for k,j in [('t',tiles.transpose(1,0,2)),('y',tiles),('r',tiles[:,::-1]),('z',tiles[::-1]),('a',tiles[::-1].transpose(1,0,2)),('b',tiles[:,::-1].transpose(1,0,2)),('c',tiles[::-1,::-1].transpose(1,0,2)),('d',tiles[::-1,::-1])]:
        yield k,tex_hash(j.tobytes())

def build():
    with RAW.open('rb') as binary, (ANALYSIS/'candidats.tsv').open('w',encoding='utf8') as out:
        for i,r in enumerate(load_index()):
            binary.seek(r['offset'])
            data=binary.read(r['size'])
            if r['hash']!=tex_hash(data): raise IOError('Invalid print')
            out.write(str(i)+'\t'+'\t'.join(s for _,s in variants(data,r['w'],r['h']))+'\n')
            if i%5000==0:print(i,flush=True)

def audit(trial):
    targets={}
    log=emplacement(trial)/'profil'/'textures.log'
    for line in log.read_text().splitlines():
        p=line.split()
        if len(p)==7: targets[p[2]]=tuple(map(int,p[3:6]))
    rows=list(load_index())
    result=collections.Counter()
    records=[]
    for line in (ANALYSIS/'candidats.tsv').read_text(encoding='ascii').splitlines():
        i,*codes=line.split('\t')
        r=rows[int(i)]
        for label,code in zip('tyrzabcd',codes):
            if code not in targets:continue
            w,h,fmt=targets[code]
            result[label]+=1
            records.append((label,code,w,h,fmt,r['w'],r['h'],r['fmt'],r['name']))
    print(len(targets),'en jeu',result)
    (emplacement(trial)/'correspondances.tsv').write_text(''.join('\t'.join(map(str,row))+'\n' for row in records),encoding='utf8')
    for record in records[:10]:print(record)
if __name__=='__main__':
    if len(sys.argv)==1: build()
    else: audit(sys.argv[1])
