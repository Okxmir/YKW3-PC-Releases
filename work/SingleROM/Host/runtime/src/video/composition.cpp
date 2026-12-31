#include "video/composition.h"
#include <mutex>
#include <algorithm>
#include <cmath>
#include <atomic>
#include <fstream>
#include <iomanip>

namespace composition {
namespace {
View writing,reading;
std::mutex mutex;
std::atomic<bool> enabled{false};
std::atomic<Page> current{Page::Other};
Page identify(const std::vector<Layer>& list){
    bool pad=false,book=false,medals=false,grid=false,mask=false,viewer=false,inventory=false;
    bool board=false,unpin=false,battle=false,ready=false,stock=false,withItem=false,hand=false,weapon=false;
    for(const auto& a:list){
        // The small map is still submitted beneath the destination card.
        // Match the active card before testing for the background map.
        if(a.hash==0xd69531203f08d314ULL && a.x0<0 && a.x1>320 && a.y0<12 && a.y1>150)
            return Page::SwitchHero;
        if(a.hash==0xe0a19bcd9134d166ULL) {
            battle=true;
            ready|=a.x0>=62 && a.x0<68 && a.x1>=257 && a.y0>=55 && a.y0<67;
            hand|=a.x0<=1 && a.x1>=319 && a.y0<0 && a.y1>=36 && a.y1<=44;
        }
        board|=pin_board(a);
        unpin|=pin_key(a);
        stock|=a.hash==0x81436f4e288e06d8ULL;
        withItem|=a.hash==0x380b63254add15f9ULL && a.y0<=2;
        weapon|=a.hash==0x7ebea3b3af44c633ULL;
        if(a.hash==0xd6bad5a4a915510aULL)pad=true;
        if(a.hash==0xf423488490f43989ULL)book=true;
        if(a.hash==0x50a019f8f64ae967ULL){
            medals=true;
            if(a.x0>=94 && a.x0<=97 && a.x1>222 && a.y1>=199)grid=true;
        }
        if(a.hash==0x3c24a5654947aa87ULL)mask=true;
        if(a.hash==0xa7f5662d6866dc32ULL){
            if(a.y0>=20 && a.y0<30 && a.x0>3 && a.x0<10 && a.x1>=310 && a.y1>200)viewer=true;
            if(a.x0<0 && a.x1>320)inventory=true;
        }
    }
    if(std::any_of(list.begin(),list.end(),[](auto& a){return a.hash==0xdb1482cb57756bdaULL;}) &&
       std::any_of(list.begin(),list.end(),[](auto& a){return a.hash==0xa73afb9e2c782c0dULL;})){
        for(const auto& a:list)
            if(a.hash==0xdb1482cb57756bdaULL && a.x0<3 && a.y0>200 && a.x1<80)return Page::WorldMap;
        return Page::Map;
    }
    if(weapon)return Page::Charge;
    if(board && unpin)return Page::Aiming;
    if(battle) {
        if(stock || (withItem && hand))return Page::BattleItems;
        return ready?Page::Ready:Page::Battle;
    }
    if(viewer && (book||medals))return Page::Viewer;
    if(book)return Page::Library;
    if(medals && grid)return Page::Team;
    if(medals && (mask||inventory))return Page::Collection;
    if(pad)return Page::Pad;
    if(medals)return Page::Friends;
    return Page::Other;
}
}
Page page(){return current.load(std::memory_order_relaxed);}
bool active(){return enabled.load(std::memory_order_relaxed);}
void enable(bool state){enabled.store(state,std::memory_order_relaxed);}
void add(bool top,const Layer &draw){
    auto &list=top?writing.top:writing.bottom;
    if(list.size()<1536) list.push_back(draw);
}
void glyph(float x0,float y0,float x1,float y1){
    if(x1<=0||y1<=0||x0>=320||y0>=240||x0>=x1||y0>=y1)return;
    for(auto& line:writing.lines){
        if(std::fabs((line.y0+line.y1)-(y0+y1))>10)continue;
        line={std::min(x0,line.x0),std::min(y0,line.y0),std::max(x1,line.x1),std::max(y1,line.y1)};
        return;
    }
    if(writing.lines.size()<28)writing.lines.push_back({x0,y0,x1,y1});
}
bool keep(const Layer &a) {
    if(a.perspective || !a.hash) return false;
    // Transparent foreground replay excludes the double-screen wallpaper, full-screen tint
    // and generic menu banners. All glyphs and button parts still go through their own TEV.
    if(a.x0<2 && a.x1>318 && a.y0<2 && a.y1>238) return false;
    switch(a.hash) {
    case 0x36de8ba0a39c1b3aULL:
        return !(a.x0<1 && a.x1>319 && (a.y1-a.y0)>70);
    case 0xaba6add3340884c1ULL:
        return a.x1-a.x0<290;
    case 0x78a49397a3ec131cULL:
    case 0x210cb26ececececfULL: // ribbon across save and name controls
    case 0x428728366659fe81ULL:
    case 0xbdcb22ab7cbb725dULL:
    case 0x4b9543c12e015795ULL:
        return false;
    case 0x9f2840c242dda948ULL:
        return !(a.x0<2 && a.x1>318 && a.y0>170);
    default: return true;
    }
}
void present(bool top,SDL_GPUTexture *foreground,int w,int h,District district) {
    auto &source=top?writing.top:writing.bottom;
    std::lock_guard lk(mutex);
    auto &target=top?reading.top:reading.bottom;
    target.swap(source);
    if(!top) {
        Page p=identify(target);
        auto upper=[&](uint64_t id){
            return std::any_of(reading.top.begin(),reading.top.end(),[&](const auto& a){return a.hash==id;});
        };
        // A newly acquired medal uses the same book over a live scene.
        // Leave the cinematic camera alone in that case.
        if((p==Page::Friends||p==Page::Pad||p==Page::SwitchHero) && !upper(0x6d9e9080cac72f84ULL))p=Page::Other;
        if((p==Page::Library||p==Page::Team||p==Page::Collection)&& !upper(0xd1be983d0ae74c6cULL))p=Page::Other;
        if((p==Page::Ready||p==Page::Battle||p==Page::BattleItems||p==Page::Aiming||p==Page::Charge)&& !upper(0xc9cf23302b59d8baULL))p=Page::Other;
        current.store(p,std::memory_order_relaxed);
        // A dot or apostrophe sits much lower/higher than a capital.
        // PICA may even submit the accents before the body of their word.
        // Join intersecting glyph runs after collecting the entire plane.
        auto& rows=writing.lines;
        if(rows.size()>1){
            std::sort(rows.begin(),rows.end(),[](auto& a,auto& b){
                return a.y0!=b.y0?a.y0<b.y0:a.y1>b.y1;
            });
            size_t n=0;
            for(auto g:rows){
                if(n){
                    auto &p=rows[n-1];
                    float overlap=std::min(p.y1,g.y1)-std::max(p.y0,g.y0);
                    float small=std::min(p.y1-p.y0,g.y1-g.y0);
                    if(overlap>=small*.4f){
                        p={std::min(g.x0,p.x0),std::min(g.y0,p.y0),std::max(g.x1,p.x1),std::max(g.y1,p.y1)};
                        continue;
                    }
                }
                rows[n++]=g;
            }
            rows.resize(n);
        }
        reading.lines.swap(writing.lines);
        writing.lines.clear();
        reading.foreground=foreground;
        reading.district=district;
        reading.fg_width=w;reading.fg_height=h;
    }
    source.clear();
    (top?reading.top_id:reading.bottom_id)++;
}
Frame freeze(bool top) {
    std::lock_guard lk(mutex);
    auto v=std::make_shared<View>();
    if(top){
        v->top=reading.top;
        v->top_id=reading.top_id;
    }else{
        v->bottom=reading.bottom;
        v->bottom_id=reading.bottom_id;
        v->lines=reading.lines;
        v->foreground=reading.foreground;
        v->fg_width=reading.fg_width; v->fg_height=reading.fg_height;
        v->district=reading.district;
    }
    return v;
}
// Only SDL touches the published view, including the snapshot/click console.
// Avoid recopying its layer vectors when a 30 Hz scene is held at 60 Hz.
namespace { thread_local View shown; }
void show(bool top,const Frame& frame) {
    if(top){
        if(!frame){shown.top.clear();shown.top_id=0;}
        else if(shown.top_id!=frame->top_id){
            shown.top=frame->top;
            shown.top_id=frame->top_id;
        }
    }else if(!frame){
        shown.bottom.clear(); shown.lines.clear(); shown.bottom_id=0;
        shown.foreground=nullptr;
        shown.fg_width=shown.fg_height=0;
        shown.district={};
    }else if(shown.bottom_id!=frame->bottom_id){
        shown.bottom=frame->bottom;
        shown.bottom_id=frame->bottom_id;
        shown.lines=frame->lines;
        shown.foreground=frame->foreground;
        shown.fg_width=frame->fg_width; shown.fg_height=frame->fg_height;
        shown.district=frame->district;
    }
}
const View& visible() { return shown; }
void dump(const std::filesystem::path& path) {
    const auto& v=visible();
    std::ofstream f(path);
    f<<"screen\tframe\thash\tw\th\tfmt\tvertices\tx0\ty0\tx1\ty1\talpha\tdepth\n";
    for(int idx:{0,1})for(auto &a:idx?v.bottom:v.top)
        f<<idx<<'\t'<<(idx?v.bottom_id:v.top_id)<<'\t'<<std::hex<<std::setfill('0')<<std::setw(16)<<a.hash<<std::dec
          <<'\t'<<a.width<<'\t'<<a.height<<'\t'<<a.format<<'\t'<<a.count<<'\t'<<std::fixed<<std::setprecision(2)
          <<a.x0<<'\t'<<a.y0<<'\t'<<a.x1<<'\t'<<a.y1<<'\t'<<a.alpha<<'\t'<<a.perspective<<'\n';
}
}
