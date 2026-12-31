"""Report measured wall-clock estimates, never the UI's stage percentages."""
import math
import time
from collections import deque

def report(seconds,scope='render'):
    print('#eta',scope,math.ceil(seconds),flush=True)

class Rate:
    def __init__(self,total):
        self.total=total
        self.done=0
        self.start=None
        self.samples=deque()

    def add(self,amount):
        self.done+=amount
        now=time.monotonic()
        # First output includes library and GPU initialization. It is finished
        # work, but its startup delay must not be multiplied by every frame.
        if self.start is None:
            self.start=self.last=now
            self.base=self.done
            self.samples.append((now,self.done))
        if self.done>=self.total:
            report(0)
            return
        if now-self.last<1:return
        self.last=now
        self.samples.append((now,self.done))
        while len(self.samples)>2 and self.samples[1][0]<now-35:self.samples.popleft()
        if now-self.start<2 or self.done<=self.base:return
        then,base=self.samples[0]
        recent=(self.done-base)/max(.001,now-then)
        overall=(self.done-self.base)/(now-self.start)
        speed=.55*overall+.45*recent
        if speed>0:report((self.total-self.done)/speed)

def cost(group,batch):
    # Work in source pixels including the model apron. Batches preserve empty
    # slots to match the original convolutions, even for a single edition.
    w,h,scale,strength,_=group
    pad=min(18,min(w,h)-1)*2
    return len(batch)*((w+pad)*(h+pad) if strength else w*h*(scale/4)**2)

def frames_left(selected,common,local):
    todo={}
    for name,info in selected.items():
        dest=local if '0103' in name else common
        if not (dest/(name+'.yhv')).exists():
            todo[name]=info['unique']*(info['height']//240)
        if not (dest/(name+'.yvc')).exists() and info['variants']:
            todo[name+'.alt']=len(info['variants'])
    return todo

