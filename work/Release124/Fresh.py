from pathlib import Path
import sys,os,json
here=Path(__file__).parent
sys.path.insert(0,str(here/'Fresh/Builder'))
import bootstrap as b
before=json.loads((Path(os.environ['OLD_BUILDER'])/'downloads.json').read_text('utf8'))
assert before=={k:v for k,v in b.DEPS.items() if not k.startswith('dml_')}
print('Original downloads unchanged, new AMD-only bytes:',sum(v[2] for k,v in b.DEPS.items() if k.startswith('dml_')))
path=b.dml_packages()
assert not list(b.CACHE.iterdir())
time0=(path/'.ready').stat().st_mtime_ns
assert path==b.dml_packages() and time0==(path/'.ready').stat().st_mtime_ns
assert not list(b.CACHE.iterdir())
print('Second call used the installed dependencies')
sys.path[:0]=[str(here/'Lab/Runtime/Packages'),str(here/'CPU')]
import enhance as m
net=m.Anime()
assert net.accelerator is None
# Explicitly select a real non-HIP interpreter to exercise failure handling.
os.environ['Y3_ROCM_PYTHON']=sys.executable
assert b.hip_python()==Path(sys.executable)
net.providers=m._providers(b.dxgi_adapters()[0])
net._select()
assert net.accelerator and net.accelerator.kind=='DirectML'
net.accelerator.close()
print('Non-HIP interpreter recovered through DirectML')
