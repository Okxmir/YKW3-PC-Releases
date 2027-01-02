"""Stage the same HD production pipeline with Linux paths in a new bundle."""
from pathlib import Path
import shutil,sys
target=Path(sys.argv[1])/'Builder'
shutil.copytree('work/Release136/Fresh/Builder',target)
shutil.copy('out/codec.so',target/'libykw3codec.so')
for f in ('linux_setup.py','bootstrap.py'):shutil.copy('linux/'+f,target/f)
for path in target.glob('*.py'):
    source=path.read_text(encoding='utf-8')
    source=source.replace('creationflags=subprocess.CREATE_NO_WINDOW','creationflags=0')
    source=source.replace("'Builder.exe'","'Launcher'").replace("'codec.dll'","'libykw3codec.so'").replace("'Engine.exe'","'Engine'").replace("'tools/ctrx.exe'","'tools/ctrx'")
    if path.name=='calibrate.py':
        source=source.replace("LANG+'.dll'","LANG+'.so'").replace('YKW3_TEST_DATA=str(profile)','YKW3_TEST_DATA=str(profile),YKW3_DATA=str(profile)')
    if path.name=='entry.py':
        source=source.replace("DATA=ROOT/'Data'","DATA=Path(os.environ['Y3_HOME'])/'Data'").replace('disk_usage(ROOT)','disk_usage(DATA)').replace('create(ROOT,WORK','create(DATA.parent,WORK')
    if path.name=='movies.py':
        # The desktop JPEG library on Ubuntu 24.04 lacks the tj3 API.
        source=source[:source.index('_tj=C.CDLL')]+"""import io
from PIL import Image
_thread=threading.local()
class Encoder:
    def __init__(self):
        self.z=zstd.ZstdCompressor(level=1,write_checksum=True)
    def encode(self,rgb,quality):
        h,w,c=rgb.shape
        if c!=3 or rgb.dtype!=np.uint8:raise ValueError('Expected RGB8')
        rgb=np.ascontiguousarray(rgb)
        image=Image.fromarray(rgb)
        if dll.monochrome(rgb.ctypes.data,w*h):image=image.getchannel(0)
        data=io.BytesIO()
        image.save(data,format='JPEG',quality=quality,subsampling=0,optimize=True)
        return data.getvalue()

"""+source[source.index('def jpeg('):]
    compile(source,str(path),'exec')
    path.write_text(source,encoding='utf-8')
