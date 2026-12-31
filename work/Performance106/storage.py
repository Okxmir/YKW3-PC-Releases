"""Time the same 64 KiB reads on both drives, without the Windows file cache."""
from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import time, random, statistics, hashlib
k=c.WinDLL('kernel32', use_last_error=True)
def function(name,r,*args):
    func=getattr(k,name)
    func.restype=r
    func.argtypes=args
    return func
H,D,P=w.HANDLE,w.DWORD,c.c_void_p
open_file=function('CreateFileW', H,w.LPCWSTR,D,D,P,D,D,H)
seek=function('SetFilePointerEx',w.BOOL,H,c.c_longlong,P,D)
read=function('ReadFile',w.BOOL,H,P,D,c.POINTER(D),P)
close=function('CloseHandle',w.BOOL,H)
buf=c.create_string_buffer(65536+4096)
aligned=(c.addressof(buf)+4095)&~4095
def need(ok):
    if not ok: raise c.WinError(c.get_last_error())
root=Path(__file__).parent
files=[line.split('\t') for line in (root/'ReadCache.tsv').read_text().splitlines()]
prng=random.Random(106)
offsets=[(i,prng.randrange(int(row[0])//65536)*65536) for i,row in enumerate(files) for _ in range(12)]
prng.shuffle(offsets)
def sample(drive):
    timings=[]
    handles=[]
    digest=hashlib.sha256()
    try:
        for row in files:
            handle=open_file(row[drive],0x80000000,7,None,3,0x20000000,None)
            need(handle!=H(-1).value)
            handles.append(handle)
        size=D()
        for i,offset in offsets:
            f=handles[i]
            start=time.perf_counter_ns()
            need(seek(f,offset,None,0))
            need(read(f,aligned,65536,c.byref(size),None) and size.value==65536)
            timings.append((time.perf_counter_ns()-start)/1e6)
            digest.update(c.string_at(aligned,65536))
    finally:
        for f in handles: close(f)
    print(files[0][drive][:2],len(timings),'reads; ms median, p95, total:',statistics.median(timings),statistics.quantiles(timings,n=20)[18],sum(timings))
    return digest.digest()
if sample(3)!=sample(4):raise RuntimeError('Content mismatch')
print('Identical samples')
