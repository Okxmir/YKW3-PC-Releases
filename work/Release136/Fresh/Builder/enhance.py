"""Real-ESRGAN AnimeVideo v3 on CPU, CUDA or Radeon. Loads only the official CNNN coefficients. No code deserialization. Mask channels remain independent."""
# Run the Radeon kernel in a private helper. PyTorch/ROCm uses its own
# Python ABI; a driver or runtime failure must not terminate the HD build.
import sys, os, hashlib, mmap, struct
from pathlib import Path
_TILE=512
_HALO=18
_MAPPING=4*48*_TILE*_TILE
_DIGEST='548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d'

def _weights(path):
    import numpy as np
    if hashlib.sha256(path.read_bytes()).hexdigest()!=_DIGEST:raise ValueError('Incorrect Real-ESRGAN model')
    layers=[]
    with path.open('rb') as f:
        def read(n,dtype):
            a=np.fromfile(f,dtype=dtype,count=n)
            if len(a)!=n or not np.isfinite(a).all():raise ValueError('Incomplete coefficients')
            return a.astype(np.float32,copy=False)
        for i in range(18):
            if f.read(4)!=b'\x47\x6b\x30\x01':raise ValueError('Missing fp16 marker')
            cin=3 if not i else 64
            cout=48 if i==17 else 64
            w=read(cin*cout*9,'<f2').reshape(cout,cin,3,3)
            b=read(cout,'<f4')
            a=read(cout,'<f4') if i<17 else None
            layers.append((w,b,a))
        if f.read(1):raise ValueError('Trailing coefficients')
    return layers

def _directml(layers,adapter):
    import onnxruntime as ort
    from onnx import helper as H,numpy_helper as N,TensorProto
    if 'DmlExecutionProvider' not in ort.get_available_providers():raise RuntimeError('DirectML missing')
    nodes,params=[],[]
    x='x'
    for i,(w,b,slope) in enumerate(layers):
        weight,bias,y='w%d'%i,'b%d'%i,'c%d'%i
        params.extend([N.from_array(w,weight),N.from_array(b,bias)])
        nodes.append(H.make_node('Conv',[x,weight,bias],[y],pads=[1,1,1,1],kernel_shape=[3,3]))
        x=y
        if slope is not None:
            a,x='s%d'%i,'a%d'%i
            params.append(N.from_array(slope.reshape(-1,1,1),a))
            nodes.append(H.make_node('PRelu',[y,a],[x]))
    def tensor(name,c):
        return H.make_tensor_value_info(name,TensorProto.FLOAT,['n',c,'h','w'])
    graph=H.make_graph(nodes,'animevideov3',[tensor('x',3)],[tensor(x,48)],params)
    model=H.make_model(graph,ir_version=9,opset_imports=[H.make_opsetid('',17)])
    opts=ort.SessionOptions()
    opts.enable_mem_pattern=False
    opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    opts.intra_op_num_threads=1
    opts.add_session_config_entry('session.disable_cpu_ep_fallback','1')
    session=ort.InferenceSession(model.SerializeToString(),opts,
        providers=[('DmlExecutionProvider',{'device_id':str(adapter)})])
    session.disable_fallback()
    if session.get_providers()[0]!='DmlExecutionProvider':raise RuntimeError('DirectML device unavailable')
    return lambda x:session.run(None,{'x':x})[0]

def _rocm(layers):
    import torch
    if not getattr(torch.version,'hip',None) or not torch.cuda.is_available():
        raise RuntimeError('PyTorch with ROCm required')
    idx=max(range(torch.cuda.device_count()),key=lambda i:torch.cuda.get_device_properties(i).total_memory)
    props=torch.cuda.get_device_properties(idx)
    if 'gfx' not in str(getattr(props,'gcnArchName','')) and 'radeon' not in props.name.lower():
        raise RuntimeError('No AMD HIP adapter')
    dev=torch.device('cuda',idx) # ROCm exposes HIP tensors through this API
    return _torch_pass(layers,dev)

def _torch_pass(layers,dev):
    import torch
    import torch.nn.functional as F
    weights=[tuple(None if t is None else torch.from_numpy(t).to(dev) for t in layer) for layer in layers]
    @torch.inference_mode()
    def run(x):
        y=torch.from_numpy(x).to(dev)
        for w,b,a in weights:
            y=F.conv2d(y,w,b,padding=1)
            if a is not None:y=F.prelu(y,a)
        return y.cpu().numpy()
    return run

def _worker():
    backend,adapter,tag,model,packages=sys.argv[2:]
    if backend=='DirectML':
        sys.path[:0]=[packages,str(Path(__file__).resolve().parents[1]/'Runtime'/'Packages')]
    import numpy as np
    layers=_weights(Path(model))
    if backend=='DirectML':run=_directml(layers,int(adapter))
    elif backend=='ROCm':run=_rocm(layers)
    else:raise ValueError(backend)
    # A single outstanding batch. The input is consumed before its mapping
    # is reused for the larger result. No frame or user data goes to disk.
    with mmap.mmap(-1,_MAPPING,tagname=tag) as shared:
        reply=sys.stdout.buffer
        reply.write(b'R');reply.flush()
        while True:
            header=sys.stdin.buffer.read(16)
            if not header:break
            n,h,w,p=struct.unpack('<4I',header)
            if (min(n,h,w)<1 or n*h*w>_TILE**2 or p>_HALO or max(h,w)>4096
                    or n*3*(h+2*p)*(w+2*p)*4>_MAPPING):
                raise ValueError('Invalid tile')
            x=np.ndarray((n,3,h+2*p,w+2*p),dtype=np.float32,buffer=shared)
            y=run(x)
            if y.shape!=(n,48,h+2*p,w+2*p) or y.dtype!=np.float32:raise ValueError('Invalid output')
            out=np.ndarray((n,48,h,w),dtype=np.float32,buffer=shared)
            out[:]=y[:,:,p:p+h,p:p+w]
            del x,y,out
            reply.write(b'K');reply.flush()

if __name__=='__main__' and sys.argv[1:2]==['--radeon-worker']:
    _worker()
    raise SystemExit(0)



import time
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[1]
MODEL=Path(os.environ['Y3_MODEL'])
DIGEST=_DIGEST

def device():
    if not torch.cuda.is_available():
        torch.set_num_threads(max(1,min(10,(os.cpu_count() or 4)-1)))
        return torch.device('cpu')
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark=False
    return torch.device('cuda:0')


class _Accelerator:
    def __init__(self,kind,python,adapter,packages=''):
        import atexit,queue,subprocess,threading,uuid
        self.kind=kind
        self.process=None
        self.shared=None
        self.events=queue.Queue()
        tag='y3-render-'+uuid.uuid4().hex
        self.shared=mmap.mmap(-1,_MAPPING,tagname=tag)
        try:
            self.process=subprocess.Popen([str(python),'-I','-B','-u',str(Path(__file__).resolve()),
                '--radeon-worker',kind,str(adapter),tag,str(MODEL),str(packages)],
                creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            def receive(pipe,events):
                try:
                    while msg:=pipe.read(1):events.put(msg)
                finally:events.put(None)
            self.reader=threading.Thread(target=receive,args=(self.process.stdout,self.events),daemon=True)
            self.reader.start()
            if self.events.get(timeout=90)!=b'R':raise RuntimeError('GPU helper did not start')
            atexit.register(self.close)
        except BaseException:
            self.close()
            raise

    def close(self):
        import subprocess,atexit
        atexit.unregister(self.close)
        if self.process is not None:
            proc,self.process=self.process,None
            try:proc.stdin.close()
            except OSError:pass
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=5)
            proc.stdout.close()
        if self.shared is not None:
            self.shared.close()
            self.shared=None

    def convolve(self,padded,p):
        n,_,height,width=padded.shape
        height-=2*p
        width-=2*p
        # Apply reflection exactly once at the image boundary. For internal
        # tiles the halo consists entirely of neighbouring source pixels.
        # For a very thin image the outer reflect margin is smaller than
        # the receptive field. Use one strip, never a partial internal halo.
        tile=max(height,width) if p<_HALO else _TILE
        if tile>4096 or (tile>_TILE and height*width>_TILE**2):
            raise ValueError('Strip exceeds GPU limits')
        dst=torch.empty((n,48,height,width),dtype=torch.float32)
        for y in range(0,height,tile):
            for x in range(0,width,tile):
                h,w=min(tile,height-y),min(tile,width-x)
                step=max(1,_TILE**2//((h+2*p)*(w+2*p)))
                for offset in range(0,n,step):
                    batch=min(step,n-offset)
                    view=padded[offset:offset+batch,:,y:y+h+2*p,x:x+w+2*p]
                    np.ndarray(view.shape,np.float32,buffer=self.shared)[:]=view.numpy()
                    self.process.stdin.write(struct.pack('<4I',batch,h,w,p))
                    self.process.stdin.flush()
                    if self.events.get(timeout=60)!=b'K':raise RuntimeError('GPU process stopped')
                    chunk=dst[offset:offset+batch,:,y:y+h,x:x+w]
                    chunk.numpy()[:]=np.ndarray(chunk.shape,np.float32,buffer=self.shared)
        if not torch.isfinite(dst).all():raise ValueError('Non-finite HD pixels')
        return dst

def _providers(device):
    import bootstrap
    try:
        hip=bootstrap.hip_python()
        if hip:yield 'ROCm',hip,device[0],''
    except Exception as exc:print('ROCm detection:',exc,flush=True)
    try:yield 'DirectML',sys.executable,device[0],bootstrap.dml_packages()
    except Exception as exc:print('DirectML installation:',exc,flush=True)



class Anime:
    def __init__(self):
        self.dev=device()
        self.dtype=torch.float16 if self.dev.type=='cuda' else torch.float32
        if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=DIGEST:
            raise RuntimeError('Version du modèle inattendue')
        self.layers=[]
        with MODEL.open('rb') as f:
            def read(n,dtype):
                a=np.fromfile(f,dtype=dtype,count=n)
                if len(a)!=n or not np.isfinite(a).all(): raise ValueError('Coefficients incomplets')
                return torch.from_numpy(a).to(self.dev,dtype=self.dtype)
            for i in range(18):
                if f.read(4)!=b'\x47\x6b\x30\x01': raise ValueError('Marqueur fp16 absent')
                cin=3 if not i else 64
                cout=48 if i==17 else 64
                w=read(cin*cout*9,'<f2').reshape(cout,cin,3,3).contiguous(memory_format=torch.channels_last)
                b=read(cout,'<f4')
                slope=read(cout,'<f4') if i<17 else None
                self.layers.append((w,b,slope))
            if f.read(1): raise ValueError('Coefficients en excès')
        print(f'Real-ESRGAN animevideov3 | {(torch.cuda.get_device_name(0) if self.dev.type=='cuda' else 'CPU')} | PyTorch {torch.__version__}',flush=True)

        self.accelerator=None
        if self.dev.type=='cpu':
            adapter=getattr(sys.modules.get('bootstrap'),'RADEON',None)
            if adapter:
                print('AMD adapter:',adapter[3],flush=True)
                self.providers=_providers(adapter)
                self._select()

    @torch.inference_mode()
    def _select(self):
        # Qualify the exact driver and backend before writing a single asset.
        # Check multiple shapes against the same CPU weights. A slow integrated
        # device should not make a build take longer than the existing renderer.
        for args in self.providers:
            candidate=None
            try:
                candidate=_Accelerator(*args)
                rng=torch.Generator().manual_seed(3187)
                for shape in [(2,3,13,23),(1,3,128,160)]:
                    x=torch.rand(shape,generator=rng)
                    ref=self.model(x)
                    actual=self._gpu_model(candidate,x)
                    error=(ref-actual).abs()*255
                    if not torch.isfinite(error).all() or error.max()>.5 or error.mean()>.01:
                        raise ValueError('HD precision check failed')
                def elapsed(fn):
                    start=time.perf_counter()
                    fn()
                    return time.perf_counter()-start
                cpu=min(elapsed(lambda:self.model(x)) for _ in range(2))
                gpu=min(elapsed(lambda:self._gpu_model(candidate,x)) for _ in range(2))
                print(f'{args[0]} test  /  CPU {cpu*1000:.1f} ms  /  GPU {gpu*1000:.1f} ms',flush=True)
                if gpu>=cpu:raise RuntimeError('CPU faster on this device')
                self.accelerator=candidate
                print('HD textures and movies / AMD '+args[0]+' FP32',flush=True)
                return
            except Exception as exc:
                if candidate:candidate.close()
                print(args[0],'unavailable:',repr(exc),flush=True)
        print('HD textures and movies / CPU',flush=True)

    def _gpu_model(self,accelerator,x):
        p=min(18,min(x.shape[-2:])-1)
        out=accelerator.convolve(F.pad(x,(p,p,p,p),mode='reflect'),p)
        return (F.pixel_shuffle(out,4)+F.interpolate(x,scale_factor=4,mode='nearest')).clamp_(0,1)

    @torch.inference_mode()
    def model(self,x):
        while self.accelerator is not None:
            try:return self._gpu_model(self.accelerator,x)
            except Exception as exc:
                print(self.accelerator.kind,'retrying this batch:',repr(exc),flush=True)
                self.accelerator.close()
                self.accelerator=None
                self._select()
        # Full convolutions with an 18 pixel apron. No artificial seams between tiles.
        p=min(18,min(x.shape[-2:])-1)
        pad=F.pad(x,(p,p,p,p),mode='reflect').contiguous(memory_format=torch.channels_last)
        out=pad
        for w,b,a in self.layers:
            out=F.conv2d(out,w,b,padding=1)
            if a is not None: out=F.prelu(out,a)
        if p: out=out[:,:,p:-p,p:-p]
        return (F.pixel_shuffle(out,4)+F.interpolate(x,scale_factor=4,mode='nearest')).clamp_(0,1)

    def tensor(self,imgs):
        ary=np.stack([np.asarray(i) for i in imgs])
        return torch.from_numpy(ary).to(device=self.dev, dtype=self.dtype).permute(0,3,1,2).div_(255.)

    @staticmethod
    def pixels(t):
        return t.mul(255).round_().clamp_(0,255).to(dtype=torch.uint8).permute(0,2,3,1).contiguous().cpu().numpy()

    @staticmethod
    def exact(x,scale):
        # Limit the lobes of bicubic interpolation to local extrema, including transparent edges.
        y=F.interpolate(x.float(),scale_factor=scale,mode='bicubic',align_corners=False)
        hi=F.interpolate(F.max_pool2d(x,3,1,1),scale_factor=scale,mode='nearest')
        lo=F.interpolate(-F.max_pool2d(-x,3,1,1),scale_factor=scale,mode='nearest')
        return y.maximum(lo.float()).minimum(hi.float()).clamp_(0,1)

    @torch.inference_mode()
    def video(self,rgb,strength=.86):
        x=self.tensor(rgb)
        ai=self.model(x)
        original=F.interpolate(x.float(),scale_factor=4,mode='bicubic',align_corners=False).clamp_(0,1)
        result=original.lerp_(ai.float(),strength)
        return self.pixels(result)

    @torch.inference_mode()
    def textures(self,images,factor,strength,kind,alpha,protections=None):
        t=self.tensor(images)
        if kind in ('masque','polices','canaux'):
            value=self.exact(t,factor)
            if kind=='polices':
                from coverage import contours
                # Preserve the individual subpixel masks of the source glyphs.
                value[:,:3]=contours(t,factor,6,.265,.9)
            if protections:
                value=self.proteger(value,t,factor,protections)
            return self.pixels(value)
        x=t[:,:3].contiguous(memory_format=torch.channels_last)
        a=t[:,3:]
        if alpha:
            # Bleed nearby colours under fully transparent pixels. Use the original coverage later.
            filled=a
            for _ in range(3):
                denom=F.avg_pool2d(filled,3,1,1)
                new=F.avg_pool2d(x*filled,3,1,1)/denom.clamp_min(.0001)
                x=torch.where(filled>0,x,new)
                filled=filled.maximum(denom)
            aa=self.exact(a,factor)
        else:
            aa=torch.ones((t.size(0),1,t.size(2)*factor,t.size(3)*factor),device=self.dev,dtype=torch.float32)
        direct=self.exact(x,factor)
        if strength>0:
            ai=self.model(x)
            if factor==2:
                ai=F.avg_pool2d(ai,2,2)
            # Guard against new ink, especially in character names and flat UI.
            delta=ai.float()-direct
            maxdiff=.35 if kind=='libelles' else .48
            delta=delta.clamp_(-maxdiff,maxdiff)
            direct.add_(delta,alpha=strength)
        value=torch.cat([direct.clamp_(0,1),aa],dim=1)
        if protections:
            value=self.proteger(value,t,factor,protections)
        return self.pixels(value)

    @staticmethod
    def proteger(value,t,factor,protections):
        from details import corriger
        for mask in sorted(set(protections)-{0}):
            indices=[i for i,code in enumerate(protections) if code==mask]
            value[indices]=corriger(value[indices],t[indices],factor,mask)
        return value

