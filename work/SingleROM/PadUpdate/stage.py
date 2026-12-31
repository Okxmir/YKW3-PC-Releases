from pathlib import Path
import os,json,sys,hashlib,struct,zlib
here=Path(__file__).resolve().parent
src=here.parent
repo=src.parents[1]
pack=Path('D:/YoKaiWatch3-1080p/Packs')
sys.path.insert(0,str(src/'Kit/Builder'))
os.environ.update(Y3_LANGUAGE='en',Y3_WORK=str(src/'Proof/en'),Y3_PACK=str(src/'Proof'))
import pad
from overlays import load_patch,load_pixels,apply_patch
from sheets import entries
def sha(data):return hashlib.sha256(data).hexdigest()
catalog=(repo/'Reconstruction/config/Packs.txt').read_text('ascii')
assert catalog==(pack/'Catalogue-HD.txt').read_text('ascii')
base=repo/'YoKaiWatch3/HD/Commun/interface.yhd'
with base.open('rb') as f:
    record,=[r for r in entries(f) if r[0]==pad.ATLAS]
    layer=load_pixels(f,record)
print('Verified base texture',record[:5],flush=True)
proof={}
master=None
for lang in ('en','fr','it','de','es'):
    a=pack/lang/'Enseignes.yhp'
    original=a.read_bytes()
    checkline=f'{lang}\tEnseignes.yhp\t{len(original)}\t{sha(original)}'
    assert checkline in catalog,lang
    tiles=pad.render(src/'Proof'/lang,lang)
    if master is None:master=tiles
    assert tiles==master
    raw=pad.convert(original,tiles)
    assert raw==pad.convert(raw,tiles)
    destination=here/'Stage'/lang/'Enseignes.yhp'
    destination.parent.mkdir(exist_ok=True,parents=True)
    destination.write_bytes(raw)
    old=load_patch(a)
    new=load_patch(destination)
    assert old.keys()==new.keys()
    count=0
    for k in old:
        assert len(new[k])==len(old[k])
        for before,after in zip(old[k],new[k]):
            assert before[:3]==after[:3] and before[3].shape==after[3].shape
            different=(before[3]!=after[3]).any()
            assert different==(k[0]==pad.ATLAS)
            count+=int(different)
        if k[0]==pad.ATLAS:
            assert k==record[:5]
            canvas=layer.copy()
            apply_patch(canvas,new[k])
            for (x,y,w,h),payload in tiles.items():
                assert canvas[x:x+w,y:y+h].tobytes()==payload
    assert count==25
    catalog=catalog.replace(checkline,f'{lang}\tEnseignes.yhp\t{len(raw)}\t{sha(raw)}')
    proof[lang]=dict(sha256=sha(raw),previous=sha(original),size=len(raw),changed=count,total=sum(map(len,new.values())))
    print(lang,proof[lang],flush=True)
(here/'Stage/Packs.txt').write_text(catalog,encoding='ascii',newline='\n')
(here/'Stage/Report.json').write_text(json.dumps(proof,indent=2))
