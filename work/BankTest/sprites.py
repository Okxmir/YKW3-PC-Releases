from extract import open_image
from codec import tex_hash
from io import BytesIO
def load_texture(k):
 _,w,h,fmt,d=next(untile(f,ix[k]))
 return open_image(BytesIO(d),{'w':w,'h':h,'fmt':fmt,'offset':0,'size':len(d),'hash':tex_hash(d)})
atlas=load_texture('data/menu/item_icon/item_icon.xi')
atlas.save("original.png")
for n in (534,537,835):load_texture('data/menu/item_icon/item_%04d.xi'%n).save('o%d.png'%n)

