import os,sys,time
from pathlib import Path
here=Path(__file__).parent
sys.path[:0]=[str(here/'Lab/Builder'),str(here/'Lab/Runtime/Packages'),str(here/'CPU')]
import bootstrap as b
import enhance as m
import torch,numpy as np
if __name__=='__main__':
    print(b.dxgi_adapters(),flush=True)
    net=m.Anime()
    gpu=m._Accelerator('DirectML',sys.executable,b.dxgi_adapters()[0][0],b.dml_packages())
    with torch.inference_mode():
        for shape in [(2,3,13,23),(1,3,128,160),(1,3,128,160),(3,3,240,400),(1,3,128,552)]:
            x=torch.rand(shape)
            t=time.perf_counter()
            ref=net.model(x)
            u=time.perf_counter()
            out=net._gpu_model(gpu,x)
            v=time.perf_counter()
            print(shape,'CPU',(u-t)*1000,'DML',(v-u)*1000,'error',float((ref-out).abs().max()*255),float((ref-out).abs().mean()*255),flush=True)
    gpu.close()

