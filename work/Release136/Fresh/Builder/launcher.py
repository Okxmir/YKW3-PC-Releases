"""Build the launcher's artwork locally from the selected edition."""
from pathlib import Path
import os,sys
def create(root,work,pack,lang):
    dest=root/'Data'/'Artwork'/lang
    if all((dest/name).is_file() for name in ['Title.png','Town.jpg','Friends.png']):return
    sys.path.insert(1,str(root/'Runtime'/'Packages'))
    from PIL import Image
    from sheets import entries,read
    def load(path,key):
        with path.open('rb') as f:
            row,=[r for r in entries(f) if r[0]==key]
            return Image.fromarray(read(f,row))
    dest.mkdir(exist_ok=True,parents=True)
    def save(img,name,**kwargs):
        tmp=dest/('Next'+name)
        img.save(tmp,**kwargs)
        tmp.replace(dest/name)
    title=load(pack/'Languages'/lang/'Translation.yhd',{'fr':0xa4dddfc6a8df1788,'it':0x21c5e4e4cdd364cf}.get(lang,0xa4192282b385104f))
    save(title.crop((0,0,1480,808)),'Title.png')
    save(title.crop((4,900,1728,1856)).convert('RGB'),'Town.jpg',quality=97,subsampling=0)
    save(load(pack/'Common'/'Interface.yhd',0x6840b14216b49d15),'Friends.png')
    archive=work/'Source'/'romfs'/'yw_a.fa'
    if archive.is_file():
        from codec import decode
        with archive.open('rb') as f:
            for i,(offset,side) in enumerate([(1147504,48),(1152116,40),(1155320,40),(1158524,40)]):
                f.seek(offset)
                icon=decode(f.read(2*side*side),side,side,3).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                save(icon.resize((side*4,side*4),Image.Resampling.LANCZOS),'Tab%d.png'%i)
