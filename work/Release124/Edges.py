import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from Gpu import *
from torch.nn import functional as F
def run():
    net=m.Anime()
    r=(1,0x1002,12<<30,'Radeon')
    intel=(0,0x8086,512<<20,'Intel')
    assert b.radeon_device([]) is None
    assert b.radeon_device([intel]) is None
    assert b.radeon_device([intel,r])==r
    assert b.radeon_device([r,(2,0x1002,2<<30,'Radeon')])==r
    assert b.radeon_device([r]+b.dxgi_adapters()) is None
    assert b.gpu_name().startswith('NVIDIA')
    assert net.accelerator is None
    layers=m._weights(m.MODEL)
    try:m._rocm(layers)
    except RuntimeError as err:assert 'ROCm required' in str(err)
    else:raise AssertionError('Accepted CPU-only PyTorch as HIP')
    # The same kernels can be checked on the host without pretending it's a HIP device.
    run_torch=m._torch_pass(layers,torch.device('cpu'))
    with torch.inference_mode():
        x=torch.rand(2,3,33,49)
        y=torch.from_numpy(run_torch(F.pad(x,(18,)*4,mode='reflect').numpy()))[:,:,18:-18,18:-18]
        out=(F.pixel_shuffle(y,4)+F.interpolate(x,scale_factor=4,mode='nearest')).clamp_(0,1)
        assert (net.model(x)-out).abs().max()*255<.5
    print('Equipment, rejection of non-ROCm and PyTorch kernel passed',flush=True)
    adapter=b.dxgi_adapters()[0]
    net.providers=m._providers(adapter)
    net._select()
    assert net.accelerator and net.accelerator.kind=='DirectML'
    cpu=m.Anime()
    with torch.inference_mode():
        rng=torch.Generator().manual_seed(420)
        for shape in [(1,3,1,1),(3,3,17,1024),(2,3,2048,8),(1,3,520,560),(4,3,240,400)]:
            x=torch.rand(shape,generator=rng)
            ref=cpu.model(x)
            out=net.model(x)
            assert net.accelerator and torch.isfinite(out).all()
            error=(out-ref).abs()*255
            print('Edge case',shape,error.max().item(),error.mean().item(),flush=True)
            assert error.max()<=.5 and error.mean()<=.01
    net.accelerator.close()
    print('All edges passed',flush=True)
if __name__=='__main__':run()
