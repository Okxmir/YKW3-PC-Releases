"""Icon of the executable extracted from the cartridge used for this private construction."""
from codec import EXTRACT, WORK, BUILD, decode
from PIL import Image,ImageDraw
from subprocess import run,PIPE
import tempfile

def build():
    smdh=(EXTRACT.parent/'exefs'/'icon').read_bytes()
    if smdh[:4]!=b'SMDH' or len(smdh)<0x36c0:
        raise ValueError('Missing SMDH icon')
    im=decode(smdh[0x24c0:0x36c0],48,48,3).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    cli=WORK/'outils'/'esrgan'/'realesrgan-ncnn-vulkan.exe'
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        im.convert('RGB').save(temp+'/smdh.png')
        run([cli,'-i',temp+'/smdh.png','-o',temp+'/hd.png','-s','4','-n','realesr-animevideov3'],cwd=cli.parent,check=True,capture_output=True)
        im=Image.open(temp+'/hd.png').convert('RGBA')
    mask=Image.new('L',im.size,0)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,im.width-1,im.height-1),radius=33,fill=255)
    im.putalpha(mask)
    im.save(BUILD/'icone.ico',sizes=[(k,k) for k in (16,20,24,32,40,48,64,96,128,192)])
    im.save(BUILD/'icone.png')
    (BUILD/'jeu.rc').write_text('1 ICON "'+(BUILD/'icone.ico').as_posix()+'"\n',encoding='utf8')
if __name__=='__main__':build()
