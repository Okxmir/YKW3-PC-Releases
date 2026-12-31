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

