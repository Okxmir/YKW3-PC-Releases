"""Exercise the actual Linux HD path with generated pixels only."""
import os,sys,tempfile
from pathlib import Path
from io import BytesIO

def check():
    from PIL import Image
    import numpy as np
    import entry,bootstrap
    assert len(entry.wanted)==37
    bootstrap.setup()
    import codec,graphics,video,pad,scan,unpack,movies
    from enhance import Anime
    rgba=np.array(codec.decode(bytes([255,255])*256,16,16,4))
    assert rgba.shape==(16,16,4)
    rgba[:8,:8,:3]=[16,32,240]
    test=np.arange(35*20*4,dtype=np.uint8).reshape((35,20,4))
    delta=np.empty((4,20,35),dtype=np.uint8)
    assert codec.dll.planar_delta(test.ctypes.data,20,35,delta.ctypes.data)
    expected=test.copy()
    expected[:,1:,:]-=test[:,:-1,:]
    np.testing.assert_array_equal(delta,expected.transpose(2,1,0))
    grey=np.full((4,4,3),150,dtype=np.uint8)
    assert codec.dll.monochrome(grey.ctypes.data,16)
    grey[-1,-1,0]+=1
    assert not codec.dll.monochrome(grey.ctypes.data,16)
    net=Anime()
    texture=net.textures([rgba],4,.86,"normal",True)
    assert texture.shape==(1,64,64,4)
    frame=net.video([rgba[:,:,:3].copy()])
    assert frame.shape==(1,64,64,3)
    body=movies.Encoder().encode(frame[0],95)
    assert Image.open(BytesIO(body)).size==(64,64)
    print("Native codec, HD texture and movie frame OK")

if __name__=="__main__":
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'Builder'))
    with tempfile.TemporaryDirectory() as test:
        os.environ.update(Y3_LANGUAGE="fr",Y3_HOME=test,Y3_WORK=test,Y3_PACK=test)
        check()
