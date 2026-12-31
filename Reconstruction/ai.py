"""Real-ESRGAN AnimeVideo v3 on RTX. Loads only the official NCNN coefficients. No code deserialization. Mask channels remain independent."""
from pathlib import Path
import hashlib, time
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parents[1]
MODEL=ROOT/'work'/'outils'/'esrgan'/'models'/'realesr-animevideov3-x4.bin'
DIGEST='548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d'

def device():
    if not torch.cuda.is_available():
        raise RuntimeError('The CUDA processing requires a NVIDIA card and the CUDA version of PyTorch.')
    torch.set_num_threads(2)
    torch.backends.cudnn.benchmark=False
    return torch.device('cuda:0')

class Anime:
    def __init__(self):
        self.dev=device()
        if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=DIGEST:
            raise RuntimeError('Unexpected model version')
        self.layers=[]
        with MODEL.open('rb') as f:
            def read(n,dtype):
                a=np.fromfile(f,dtype=dtype,count=n)
                if len(a)!=n or not np.isfinite(a).all(): raise ValueError('Incomplete coefficients')
                return torch.from_numpy(a).to(self.dev,dtype=torch.float16)
            for i in range(18):
                if f.read(4)!=b'\x47\x6b\x30\x01': raise ValueError('Missing fp16 marker')
                cin=3 if not i else 64
                cout=48 if i==17 else 64
                w=read(cin*cout*9,'<f2').reshape(cout,cin,3,3).contiguous(memory_format=torch.channels_last)
                b=read(cout,'<f4')
                slope=read(cout,'<f4') if i<17 else None
                self.layers.append((w,b,slope))
            if f.read(1): raise ValueError('Excess coefficients')
        print(f'Real-ESRGAN animevideov3 | {torch.cuda.get_device_name(0)} | PyTorch {torch.__version__}',flush=True)

    @torch.inference_mode()
    def model(self,x):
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
        return torch.from_numpy(ary).to(device=self.dev, dtype=torch.float16).permute(0,3,1,2).div_(255.)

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
                from typography import contours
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
        from fidelity import corriger
        for mask in sorted(set(protections)-{0}):
            indices=[i for i,code in enumerate(protections) if code==mask]
            value[indices]=corriger(value[indices],t[indices],factor,mask)
        return value

def benchmark():
    a=Anime()
    root=ROOT/'work'/'essais'/'selection'
    out=root/'cuda'
    out.mkdir(exist_ok=True)
    for i in (9,16,30,2,24,32):
        name=f'{i:03}.png'
        with Image.open(root/'originaux'/name) as im:
            src=im.convert('RGBA')
        x=a.tensor([src.convert('RGB')])
        comp=a.pixels(a.model(x))[0]
        ref=np.asarray(Image.open(root/'realesr-animevideov3'/name).convert('RGB'))
        err=abs(ref.astype(float)-comp)
        print(i, 'erreur interne /255',round(err[76:-76,76:-76].mean(),3) if min(err.shape[:2])>152 else round(err.mean(),3))
        im=a.textures([src],4,.87,'art',src.getextrema()[3][0]<255)[0]
        Image.fromarray(im).save(out/name)
    video=[np.asarray(Image.open(ROOT/'work'/'essais'/'mov'/'yw3_evop_0003_eu_3.png').convert('RGB'))]*4
    a.video(video)
    t0=time.perf_counter()
    for _ in range(15): data=a.video(video)
    print(f'{60/(time.perf_counter()-t0):.2f} images/s x4 400x240, {torch.cuda.max_memory_allocated()//2**20} MiB pic')
    Image.fromarray(data[0]).save(out/'video.png')
if __name__=='__main__': benchmark()
