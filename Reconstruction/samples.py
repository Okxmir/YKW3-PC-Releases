"""Local samples with stable names for visual inspection. Do not touch the cartridge."""
import sys, random, json
from PIL import Image,ImageDraw,ImageFont
from extract import *
CHECK=WORK/'essais'/'selection'
def grid(files,out,cols=6,side=180):
    thumb=Image.new('RGB',(cols*(side+8),((len(files)+cols-1)//cols)*(side+24)),(28,32,44))
    d=ImageDraw.Draw(thumb)
    for i,(name,im) in enumerate(files):
        x,y=(i%cols)*(side+8),(i//cols)*(side+24)
        bg=Image.new('RGBA',(side,side),(115,139,160,255))
        im=im.convert('RGBA')
        scale=min(side/im.width,side/im.height)
        im=im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))),Image.Resampling.LANCZOS)
        bg.alpha_composite(im,((side-im.width)//2,(side-im.height)//2))
        thumb.paste(bg,(x+4,y+2));d.text((x+4,y+side+2),name,fill='white')
    thumb.save(out)
def select():
    samples=[]
    source=CHECK/'originaux';source.mkdir(parents=True,exist_ok=True)
    rows=list(load_index())
    rng=random.Random(310)
    checks=[
        ('portraits',5,0),('yokai',3,128),('personnages',3,256),('accessoires',1,128),
        ('decors',6,256),('interface',5,128),('libelles',3,128),('illustrations',2,128),
        ('medailles',3,0),('objets',2,0),('effets',3,64),
    ]
    for cat,num,l in checks:
        opts=[r for r in rows if r['cat']==cat and r['w']>=l and r['h']>=min(64,l) and not r['level']]
        samples.extend(rng.sample(opts,num))
    samples += [r for r in rows if '/title_u00_a.xa' in r['name'] or r['cat']=='polices']
    files=[]
    with RAW.open('rb') as f:
        for i,r in enumerate(samples):
            im=open_image(f,r)
            im.save(source/f'{i:03}.png')
            files.append((f"{i} {r['cat']} {r['format']}",im))
    (CHECK/'selection.json').write_text(json.dumps(samples,indent=2),encoding='utf8')
    grid(files,CHECK/'index.png')
if __name__=='__main__':select()
