"""Generate coverage from the same outlined letters as the PC menus."""
import sys, os
from pathlib import Path
out=Path(__file__).resolve().parent
os.environ['Y3_WORK']=str(out)
sys.path.insert(0,str(out.parent/'Release117/Kit/Builder'))
from terms import mask,G,alphabets
G['e']=(.69,'M32 58 C36 79 65 79 83 65 L95 85 C64 113 0 101 0 51 C0 -16 105 -19 99 55 Z','M31 40 L70 38 C65 16 37 15 31 40')
alphabets()
from drawing import Art,grow
from PIL import Image,ImageChops,ImageFilter

def label(name,*lines):
    t=Art(48,48,k=16)
    m=t.mask()
    for word,x,y,w,h in lines:
        shape=mask(t,word,(x/4,y/4,w/4,h/4),spacing=.10,skew=0,wave=.6)
        m=ImageChops.lighter(m,shape)
    # Round printed corners with a small disc, retaining counters and accents.
    from PIL import ImageOps
    r=6 if name.endswith(("mirror","link")) or (name.endswith("bike") and name!="frbike") else 8
    m=grow(ImageOps.invert(grow(ImageOps.invert(m),r)),r)
    rim=grow(m,22)
    with (out/(name+'.coverage')).open('wb') as f:
        for img in (m,rim):
            f.write(img.resize((192,192),Image.Resampling.LANCZOS).tobytes())

label('radar',('Radar',28,96,139,36))
label('pad',('Yo-kai',16,104,160,34),('Pad',48,142,95,34))
for lg,link,mirror,bike in [
    ('fr','Révolutions',[('Télémir',36,60,120,35),('de poche',16,100,159,40)],'Vélo'),
    ('en','D-Link',[('Pocket',23,60,148,35),('Mirapo',20,100,152,41)],'Bicycle'),
    ('de','D-Verb.',[('Portabler',14,60,166,35),('Portalex',22,100,150,33)],'Fahrrad'),
    ('es','Enlace S',[('Telespejo',12,84,168,49)],'Bicicleta'),
    ('it','C.sogno',[('Traspec',18,60,154,40),('da tasca',16,102,161,34)],'Bicicletta')]:
    label(lg+'link',(link,15 if lg=='fr' else 17,97,166 if lg=='fr' else 158,42 if lg=='it' else 37))
    label(lg+'mirror',*mirror)
    label(lg+'bike',(bike,33 if lg=='fr' else 16,97,126 if lg=='fr' else 160,42 if lg=='en' else 37))

# Store the coverage as compressed, immutable data so the EXE needs no loose files.
import zlib
target=out.parent/'SingleROM/Host/runtime/src/video/hd_shortcut_labels.inc'
with target.open('w',encoding='ascii') as emit:
    print('// Generated from menu outlines by ShortcutHD/labels.py',file=emit)
    for name in ['radar','pad']+[lg+suffix for lg in ('fr','en','de','it','es') for suffix in ('mirror','bike','link')]:
        data=zlib.compress((out/(name+'.coverage')).read_bytes(),9)
        print('inline constexpr unsigned char '+name+'[] = {',file=emit)
        for i in range(0,len(data),28):
            print('    '+','.join(map(str,data[i:i+28]))+',',file=emit)
        print('};',file=emit)
