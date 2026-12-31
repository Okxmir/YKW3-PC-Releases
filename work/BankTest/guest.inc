#include "gift.h"
namespace gift {
static uint32_t call(const Ctx& in,uint32_t addr,uint32_t a=0,uint32_t b=0,uint32_t c=0){
    Ctx t=in;
    t.r[0]=a;t.r[1]=b;t.r[2]=c;t.r[3]=0;
    auto fn=kernel::lookup(addr); if(!fn)return 0;
    fn(&t);return t.r[0];
}
static int quantity(const Ctx& in,const Gift& g){
    const auto bag=call(in,0x74d918,g.id,0);
    if(!bag)return -1;
    auto handle=call(in,0x503244,bag,g.id);
    if(!handle)return 0;
    uint32_t type=(handle>>12)&15;if(type>4)return -1;
    auto slot=call(in,0x85e0ac,bag+4+44*type,handle);
    if(!slot || !mem::is_committed(slot))return -1;
    auto table=rd32(slot);
    if(table<0x100000||table>=0x928000)return -1;
    auto view=call(in,rd32(table+16),slot);
    if(!view||!mem::is_committed(view)||rd32(view+4)!=g.id)return -1;
    return rd8(view+8);
}

static bool event(Ctx* c,uint32_t target){
    if(!installed.load(std::memory_order_relaxed))return false;
    static thread_local bool inside=false;
    if(inside)return false;
    if(target==0x53b558 && c->r[3]==2 && c->r[2]>0x08000000 && c->r[2]<0x18000000 && mem::is_committed(c->r[2]+4) && rd32(c->r[2]+4)==0x424e4b31){
        if(!panel)LOG("banque: appel %08x",target);
        if(panel==0){LOG("banque: guichet natif");panel=10+rd32(c->r[2]+12);}
        c->r[1]=panel>0?1:0;
        if(!c->r[1]){panel=0;LOG("banque: fin du guichet");}
        kernel::lookup(0x115230)(c);
        c->r[0]=1;
        return true;
    }
    if(pending.load()<0 || !kernel::current_thread() || kernel::current_thread()->id!=1)return false;
    const int idx=pending.exchange(-1);
    if(idx<0 || idx>=175 || panel<=0){answer=-1;return false;}
    inside=true;
    const auto& g=list[idx];
    // Run the same inventory checks as the guest's item reward commands, on its own main thread.
    int before=quantity(*c,g);
    auto fits=call(*c,0x74d044,g.id,g.quantity,0);
    uint32_t ticket=0;
    if(fits==1)ticket=call(*c,0x74d9cc,g.id,g.quantity,0);
    LOG("banque: item=%08x lot=%u fits=%u receipt=%08x",g.id,g.quantity,fits,ticket);
    LOG("banque: verification avant=%d apres=%d",before,quantity(*c,g));
    inside=false;
    answer=ticket?1:fits?-1:-2;
    return false;
}
}


