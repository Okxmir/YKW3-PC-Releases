#pragma once
#include "video/hd_shortcuts.h"
namespace hd::trial {
#include "trial_cells.inc"
#include "wheel.inc"
inline constexpr shortcuts::labels::Set localized[]={
    {frlink,frmirror,frbike}, {enlink,enmirror,enbike}, {delink,demirror,debike},
    {itlink,itmirror,itbike}, {eslink,esmirror,esbike}
};
static_assert(std::size(localized)==std::size(shortcuts::sheets));
inline void apply(uint64_t hash,int width,shortcuts::Bytes& dst){
    using namespace shortcuts;
    if((width!=64 && width!=256) || dst.size()!=4*width*K*width*K)return;
    const auto it=std::find(std::begin(sheets),std::end(sheets),hash);
    if(width==64 ? hash!=0x9d29518f002ec449ULL : it==std::end(sheets))return;
    // Keep the 1.0.18 variants and fallback if a compressed tile is invalid.
    shortcuts::apply(hash,width,dst);
    Bytes scratch(4*side*side);
    auto draw=[&](Cell cell,std::span<const unsigned char> data){
        uLongf len=static_cast<uLongf>(scratch.size());
        if(uncompress(scratch.data(),&len,data.data(),static_cast<uLong>(data.size()))!=Z_OK ||
           len!=scratch.size())return;
        for(int x=0;x<side;++x)
            std::copy_n(scratch.data()+4*x*side,side*4,dst.data()+4*((cell.x*K+x)*width*K+cell.y*K));
    };
    if(width==64){draw(radar,commonRadar);return;}
    const auto& lang=localized[it-std::begin(sheets)];
    draw(cells[10],lang.link);
    draw(cells[0],commonPad);
    draw(cells[8],lang.mirror);
    draw(cells[6],lang.bike);
    const auto& wheel=wheels[it-std::begin(sheets)];
    draw(cells[3],wheel.search);
    draw(cells[9],wheel.cleaner);
    draw(cells[11],wheel.drill);
}
}
