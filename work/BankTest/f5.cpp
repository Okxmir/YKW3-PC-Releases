#include "desk.h"
// One 16:9 canvas for the European game. Coordinates refer to the original 320x240 touch
// service and a 428x240 display. No input is sent to the desktop.
#include "fusion.h"
#include "NetworkAtlas.h"
#include "video/zombie_night.h"
#include "video/railway.h"
#include "Raft.h"
#include "frontend.h"
#include "log.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <fstream>
#include <array>
namespace frontend {
namespace {
using Box=SDL_FRect;
using List=std::vector<composition::Layer>;
constexpr Box whole{0,0,428,240}, lower{0,0,320,240};
constexpr uint64_t FONT=0x7f8bcf8614a9db55ULL,SMALL=0xea9784a49cce8039ULL,
 WIN=0x36de8ba0a39c1b3aULL,INFO=0xaba6add3340884c1ULL,
 DIALOG=0xd50622e52aa79f0bULL, TITLE=0xf5b229d306ef6d3fULL,
 DINNER=0x8474488030d8ddcfULL, PAUSE=0x444af7ba29aa8fbcULL,
 NAME=0x4a9a7811e2fda27dULL,KEYS=0xced81860c686fe1dULL,DIARY=0x4ef6fb45c63d0428ULL,
 PAD=0xd6bad5a4a915510aULL,MENU=0xf12155f80b9cb510ULL,MAP=0xdb1482cb57756bdaULL,
 MARK=0xa73afb9e2c782c0dULL,CHOICE=0x9f2840c242dda948ULL,LIST=0xa7f5662d6866dc32ULL;
bool has(const List &v,uint64_t id){
    return std::any_of(v.begin(),v.end(),[&](const auto& a){return a.hash==id;});
}
// mm_cmn_ds00_00 through _10, sheet 000. The Pad can change theme
// without changing the app or the player's language.
bool padWallpaper(const composition::Layer& a){
    switch(a.hash){
    case MENU: case 0x564afce51d6ab731ULL: case 0x5e7cb0e76156b62fULL:
    case 0x13301b7743eb85d2ULL: case 0x02f907b1dcbc0627ULL:
    case 0x920eb03b3c2709c3ULL: case 0x4b15f2a72e34c2a7ULL:
    case 0xd6a562358315eff8ULL: case 0x9f388370ca23010eULL:
    case 0xedb0edb01c643f74ULL: case 0xe2d9132359929659ULL:
        return a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239;
    default:return false;
    }
}
bool writing(const composition::Layer& a){return a.hash==FONT||a.hash==SMALL;}
bool has_text(const List &v){return std::any_of(v.begin(),v.end(),writing);}
bool onscreen(const composition::Layer &a){return a.x0<320 && a.x1>0 && a.y0<240 && a.y1>0;}
bool movie(const List &v){
    return std::any_of(v.begin(),v.end(),[](const auto& a){
        return a.width==512 && (a.height==512||a.height==256) && a.format==1 && a.x1-a.x0>=315;
    });
}
Box grow(Box b,float e){return {b.x-e,b.y-e,b.w+2*e,b.h+2*e};}
constexpr SDL_Color navy{29,34,64,255},cream{255,250,231,255};
constexpr SDL_FColor white{1,1,1,1};
template<class Fill>
void shape(SDL_Renderer *r,SDL_Texture *t,Box b,float radius,Fill fill,bool premul=false) {
    if(!(b.w>0 && b.h>0))return;
    if(radius<=0){
        SDL_Vertex v[4]{};
        int idx[6]={0,1,2,0,2,3};
        for(int i=0;i<4;i++){
            float a=(i==1||i==2)?1.f:0.f,c=i>1?1.f:0.f;
            v[i]={{b.x+b.w*a,b.y+b.h*c},white,{}};
            fill(v[i],a,c);
        }
        SDL_RenderGeometry(r,t,v,4,idx,6);return;
    }
    radius=std::min({radius,b.w*.5f,b.h*.5f});
    constexpr int arc=10,n=4*(arc+1);
    bool smooth=!t || premul;
    std::array<SDL_Vertex,2*n+1> v{};
    std::array<int,9*n> indices{};
    auto build=[&](int i,float x,float y){
        v[i].position={b.x+x,b.y+y};
        v[i].color=white;
        fill(v[i],std::clamp(x/b.w,0.f,1.f),std::clamp(y/b.h,0.f,1.f));
    };
    build(0,b.w*.5f,b.h*.5f);
    for(int i=0;i<n;i++){
        int corner=i/(arc+1);
        float angle=(float(corner-1)+float(i%(arc+1))/arc)*1.570796327f;
        float x=corner<2?b.w-radius:radius,y=(corner==1||corner==2)?b.h-radius:radius;
        build(i+1,x+radius*std::cos(angle),y+radius*std::sin(angle));
        int nxt=(i+1)%n+1;
        indices[i*3]=0;indices[i*3+1]=i+1;indices[i*3+2]=nxt;
        // Feather a single output pixel on rounded corners. The inner
        // geometry keeps the controls and their hit maps coincident.
        if(smooth){
            auto &o=v[i+n+1];o=v[i+1];
            o.position.x+=.248f*std::cos(angle);
            o.position.y+=.248f*std::sin(angle);
            if(premul)o.color={0,0,0,0};else o.color.a=0;
            auto p=&indices[3*n+6*i];
            p[0]=i+1;p[1]=i+n+1;p[2]=nxt+n;
            p[3]=i+1;p[4]=nxt+n;p[5]=nxt;
        }
    }
    SDL_RenderGeometry(r,t,v.data(),smooth?2*n+1:n+1,indices.data(),smooth?9*n:3*n);
}
}
void Fusion::rect(Box b,SDL_Color color,float radius){
    SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
    shape(r,nullptr,b,radius,[&](SDL_Vertex &v,float,float){
        v.color={color.r/255.f,color.g/255.f,color.b/255.f,color.a/255.f};
    });
}
void Fusion::ramp(Box b,SDL_Color a,SDL_Color z){
    SDL_SetRenderDrawBlendMode(r,SDL_BLENDMODE_BLEND);
    shape(r,nullptr,b,0,[&](SDL_Vertex &v,float,float y){
        auto mix=[&](int f,int t){return (float(f)*(1-y)+float(t)*y)/255.f;};
        v.color={mix(a.r,z.r),mix(a.g,z.g),mix(a.b,z.b),mix(a.a,z.a)};
    });
}
void Fusion::panel(Box dst,float radius){
    auto sh=grow(dst,2.f);sh.y+=1.25f;
    rect(sh,{10,9,36,95},radius+2);
    rect(grow(dst,1.7f),navy,radius+1.7f);
    rect(grow(dst,1.f),cream,radius+1.f);
}
void Fusion::quad(SDL_Texture *t,Box src,Box dst,bool rotated,float radius,float opacity){
    if(!t)return;
    SDL_SetTextureBlendMode(t,rotated && t==fg?SDL_BLENDMODE_BLEND_PREMULTIPLIED:SDL_BLENDMODE_NONE);
    SDL_SetTextureAlphaModFloat(t,1.f);
    float base=t==top?428.f:320.f;
    float k=rotated?opacity:1.f;
    bool extended=rotated && t==fg;
    float margin=extended?float(composition::bleed):0.f;
    shape(r,t,dst,radius,[&](SDL_Vertex &v,float fx,float fy){
        float u=std::clamp((src.x+fx*src.w+margin)/(base+2*margin),0.f,1.f);
        float v0=std::clamp((src.y+fy*src.h+margin)/(240.f+2*margin),0.f,1.f);
        v.tex_coord=rotated?SDL_FPoint{1-v0,1-u}:SDL_FPoint{u,v0};
        v.color={k,k,k,opacity};
    },rotated);
}
void Fusion::item(const char *role,Box src,Box dst,bool extracted,float radius,uint32_t button){
    bool overlay=extracted && fg;
    quad(overlay?fg:bottom,src,dst,overlay,radius);
    target(role,src,dst,button);
}
void Fusion::target(const char *role,Box src,Box dst,uint32_t button){
    targets.push_back({src,dst,role,button});
}
void Fusion::background(){quad(top,whole,whole);}
void Fusion::inspect_sheet(const std::filesystem::path& path){
    if(!fg || !r || !std::getenv("YKW3_TEST_DATA"))return;
    SDL_Texture *dest=SDL_GetRenderTarget(r);
    const int m=composition::bleed;
    const int ww=(320+2*m)*5,hh=(240+2*m)*5;
    SDL_Texture *proof=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_TARGET,ww,hh);
    if(!proof)return;
    if(SDL_SetRenderTarget(r,proof)){
        SDL_SetRenderDrawColor(r,0,0,0,0);
        SDL_RenderClear(r);
        quad(fg,{-float(m),-float(m),320.f+2*m,240.f+2*m},{0,0,float(ww),float(hh)},true);
        auto pic=SDL_RenderReadPixels(r,nullptr);
        if(pic){
            if(!SDL_SavePNG(pic,path.string().c_str()))LOG("inspection: %s",SDL_GetError());
            SDL_DestroySurface(pic);
        }
        SDL_SetRenderTarget(r,dest);
    }
    SDL_DestroyTexture(proof);
}
void Fusion::credits(bool stacked,bool lowerPlane){
    // The rolling type crosses from one plane to the other. Keep exactly
    // the same pitch on either side of the join. Fill the space beside the
    // column from the moving artwork without mirroring its legible lettering.
    SDL_Texture* output=SDL_GetRenderTarget(r);
    SDL_Texture* input=top;
    for(int i=0;i<2;++i){
        auto &tex=lightmap[i];
        if(!tex)tex=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA8888,SDL_TEXTUREACCESS_TARGET,i?16:128,i?9:72);
        if(!tex || !SDL_SetRenderTarget(r,tex))break;
        SDL_SetTextureBlendMode(input,SDL_BLENDMODE_NONE);
        SDL_SetTextureScaleMode(tex,SDL_SCALEMODE_LINEAR);
        SDL_RenderTexture(r,input,nullptr,nullptr);
        input=tex;
    }
    SDL_SetRenderTarget(r,output);
    if(input!=top)SDL_RenderTexture(r,input,nullptr,nullptr);
    ramp(whole,{17,19,64,127},{12,10,37,206});
    // 400 columns on the first plane and 320 centered columns on the next.
    // The 40-column non-picture strips in the source are not composited.
    rect({112,0,204,120},{11,12,41,134});
    rect({132,120,164,120},{11,12,41,134});
    quad(top,stacked?Box{0,0,428,120}:whole,{114,0,200,120});
    if(lowerPlane)quad(bottom,lower,{134,120,160,120});
    else quad(top,{42.8f,120,342.4f,120},{134,120,160,120});
}
void Fusion::curtain(float alpha){rect(whole,{8,17,45,uint8_t(255*alpha)});}
bool Fusion::hit(float x,float y,float& u,float& v,uint32_t& buttons) const{
    for(auto i=targets.rbegin();i!=targets.rend();i++){
        auto &d=i->to;auto &s=i->from;
        if(x<d.x||x>=d.x+d.w||y<d.y||y>=d.y+d.h)continue;
        u=std::clamp(s.x+(x-d.x)*s.w/d.w,0.f,319.f);
        v=std::clamp(s.y+(y-d.y)*s.h/d.h,0.f,239.f);
        // The station tab has its own hit target beside the railway map.
        if(!std::strcmp(i->role,"ligne_train") && u>=296 && v<60 &&
           std::any_of(targets.begin(),targets.end(),[](const auto& t){
               return !std::strcmp(t.role,"carte_train");
           }))return false;
        // Do not trigger keys concealed below the raid map.
        if(!std::strcmp(i->role,"plan_donjon") && ((u>=254 && v<=61) || (u>=278 && v>=151) || (u<=42 && v>=100 && v<=145)))return false;
        if(!std::strcmp(i->role,"zoom")){
            // Match the visible travel between the isolated end caps. Map the
            // extended hit area onto the native ends of the same slider.
            const float p=(y-d.y)*89.f/d.h;
            v=60.f+(p<22.6f ? p*(17.f/22.6f) : p>65.f ? 67.f+(p-65.f)*(22.f/24.f)
                                      : 17.f+(p-22.6f)*(50.f/42.4f));
        }
        // District textures are captured before their 3DS frame, so the
        // new viewport may uncover streets under old invisible buttons.
        // Leave the original map gestures alone. Ignore a press only when
        // it would activate a hidden soft key, pan arrow or slider.
        if(!std::strcmp(i->role,"plan") || !std::strcmp(i->role,"quartier")){
            if(v<26.f || u>=290.f)return false;
            if(u<=34 && v<=61 && std::any_of(targets.begin(),targets.end(),
                [](const auto& t){return !std::strcmp(t.role,"objectif");}))return false;
            if(!std::strcmp(mode,"carte")){
                if(v>=204.f || ((v>=90 && v<=140) && (u<44 || u>=275)))return false;
                if(u>=135 && u<=185 && (v<43 || v>=186))return false;
            }else if(v>=190.f && u>=149.f)return false;
        }
        // A selected move expects the small circle at a medal's centre.
        // On this prompt a click anywhere in that cell should select it.
        // Leave the live board, drawing prompts and drag gestures continuous.
        if(!std::strcmp(mode,"choix_combat") && !std::strcmp(i->role,"formation")){
            const auto center=[](float pos,float first,float length) {
                int cell=std::clamp(int(3.f*(pos-first)/length),0,2);
                return first+(cell+.5f)*length/3.f;
            };
            u=center(u,s.x,s.w);
            v=center(v,s.y,s.h);
        }
        buttons|=i->button;
        return true;
    }
    return false;
}
void Fusion::record(const std::filesystem::path& output)const{
    std::ofstream f(output);
    f<<mode<<'\n';
    for(const auto& t:targets){
        f<<t.role;
        for(Box b:{t.from,t.to})f<<' '<<b.x<<' '<<b.y<<' '<<b.w<<' '<<b.h;
        f<<' '<<t.button<<'\n';
    }
}
void Fusion::pointer(float x,float y,bool down){
    rect({x-3.1f,y-3.1f,6.2f,6.2f},navy,3.1f);
    rect({x-2.5f,y-2.5f,5,5},cream,2.5f);
    const SDL_Color c=down?SDL_Color{255,184,22,255}:SDL_Color{244,80,40,255};
    rect({x-1.6f,y-1.6f,3.2f,3.2f},c,1.6f);
}

void Fusion::draw(SDL_Renderer *renderer,SDL_Texture *upper,SDL_Texture *lowerScreen,SDL_Texture *foreground,
                  const composition::View &scene,bool expanded,SDL_Texture *district,bool padMotion){
    r=renderer;top=upper;bottom=lowerScreen;fg=foreground;
    const auto &t=scene.top,&b=scene.bottom;
    targets.clear();
    mode="jeu";canAim=false;
    const bool isMovie=movie(t);
    const bool paused=has(t,PAUSE);
    const bool player=has(b,0x04c17a6efd110441ULL);
    const bool info=has(b,WIN)&&std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==INFO && a.x1-a.x0>200;});
    const bool dialog=has(t,WIN)&&(has(t,0x428655edbbafc66bULL)||has(t,DIALOG)||has(t,INFO));
    const auto fullTint=[](const auto& a){return a.hash==WIN && a.x0<=1 && a.x1>=319 && a.y0<=1 && a.y1>=239;};
    // Do not magnify a fade-to-black left by the touch screen after
    // accepting a choice. The confirmation still belongs to the top LCD.
    const bool busy=std::any_of(b.begin(),b.end(),[&](auto& a){return a.hash!=0 && onscreen(a) && !fullTint(a);});
    if(isMovie && !paused){
        // The 400x240 movie is authored inside 400x225. Restore the original 16:9 aperture.
        quad(top,{0,7.5f,428,225},whole);
    }else background();
    // With no title yet the top LCD is the live wallpaper (or the game's
    // own full-screen fade). Do not magnify leftover keys from the other LCD.
    // Once the ribbon starts moving, use the app's normal layout immediately:
    // the game already animates the opacity of its content on both LCDs.
    if(padMotion && !std::any_of(b.begin(),b.end(),[](const auto& a){
        return a.width==64 && a.height==128 && a.x0<=1 && a.x1>=319 &&
               a.y0<0 && a.y1>0 && a.y1<24 && a.count==24;
    }))return;
    // Keep the native explanation and the network menu visible independently.
    // Both apps own this title sprite. Background textures change with the
    // player's Pad theme, including while a network dialog is open.
    const auto padPanels=[&](const char* role){
        ramp(whole,{27,20,60,255},{30,73,98,255});
        constexpr Box details{7,65,194,109}, controls{209,40.5f,212,159};
        panel(details,4);
        panel(controls,4);
        quad(top,whole,details,false,4);
        item(role,lower,controls,false,4);
    };
    static const bool onlineTest=std::getenv("YKW3_SUPABASE")!=nullptr;
    if(onlineTest && !isMovie && !expanded && std::any_of(b.begin(),b.end(),[](const auto& layer){
        return isPadNetworkAtlas(layer.hash) &&
               std::lround(layer.x0)==0 && std::lround(layer.y0)==0;
    })){
        mode="online_menu";
        padPanels("network");
        return;
    }

    // A choice list has an LCD-wide black backing, no controls above or
    // below its rows. In both presentations keep the original prompt visible.
    const auto answer_cell=[](const composition::Layer& a){
        return a.hash==WIN && a.x1-a.x0>=223 && a.y1-a.y0>25 && a.y1-a.y0<=60 && onscreen(a);
    };
    const auto answer_count=std::count_if(b.begin(),b.end(),answer_cell);
    const bool choiceList=!paused && answer_count>=2 && answer_count<=5 && (info||dialog);
    // Raft fitting and departure use both displays for different content.
    // Send the whole native touch plane through one transform, even during
    // transitions and while confirming abandon. Leave live steering alone.
    if(!isMovie && busy) {
        const unsigned raft=composition::raft::parts(t)|composition::raft::parts(b);
        if(raft && ((raft & composition::raft::Assembly) || paused || info ||
                    choiceList || has(b,LIST) || has(b,CHOICE) || (dialog && has(b,WIN)))) {
            mode=paused?"radeau_pause":(info||choiceList)?"radeau_confirmation":"radeau_menu";
            padPanels("radeau");
            return;
        }
    }


    // Both tabs (missions and item storage) keep a different live preview
    // on the top LCD. Preserve the entire touch plane, including modals,
    // before the general bag, answer, and map layout rules can split it.
    const bool zombieMenu=std::any_of(b.begin(),b.end(),composition::zombie::selector) ||
        (std::any_of(t.begin(),t.end(),composition::zombie::details) &&
         (has(b,LIST) || has(b,0x3cbd5d3d6a63caccULL) || has(b,0x0d44c38c8b5eb8caULL)));
    if(busy && !isMovie && zombieMenu){
        mode="zombie_menu";
        ramp(whole,{27,19,55,255},{29,77,91,255});
        constexpr Box preview{7,60,214,120}, controls{229,48,192,144};
        auto frame=[&](Box box,SDL_Color ink){
            panel(box,4);
            rect(grow(box,1.f),ink,5);
            rect(box,{21,18,42,255},4);
        };
        frame(preview,{116,235,215,255});
        frame(controls,{255,220,90,255});
        quad(top,whole,preview,false,3);
        item("zombie_selection",lower,controls,false,3);
        return;
    }
    // The timer_d00 sheet contains both the dial background and its
    // animated hands. Keep the whole LCD and its touch coordinates together.
    const bool alarmClock=!isMovie && busy && std::any_of(b.begin(),b.end(),[](const auto& a){
        if(a.perspective || a.width!=256 || a.height!=512 || a.format!=0)return false;
        switch(a.hash){
        case 0x7f11293d922a8d4eULL: // common
        case 0x47ad0a6f2498785dULL: // en
        case 0xb33c30dd827afcdfULL: // fr
        case 0xcfe33821ba465795ULL: // de
        case 0xce3077c0357f9e36ULL: // it
        case 0x43e1cfb35ecb8703ULL: // es
            return true;
        default: return false;
        }
    });
    if(alarmClock || (expanded && busy && !choiceList && !(dialog && has(b,WIN) && !paused))){
        mode=alarmClock?"reveil":"tactile";
        curtain(.62f);
        Box d{62,6,304,228};
        panel(d,6);
        item("tactile",lower,d,false,6);
        return;
    }
    // The vacuum uses the ordinary battle results wallpaper but has its own
    // loot screen. Keep the entire list, navigation and confirmation live.
    const auto vacuumSheet=[](const auto& a){
        if(a.perspective)return false;
        switch(a.hash){
        case 0x1671406c6580d58dULL: case 0x6423dccee5feb1f7ULL:
        case 0x27aae4fbcd2b62a5ULL: case 0xa7b58168eb370ed8ULL:
        case 0x2be9c5a77fc94574ULL: case 0xd1f2c4016a3d827bULL:
        case 0x4ca38a288e949e8aULL: case 0xb24fd47efd69983fULL:
        case 0x898069892fb3054bULL: case 0xecbd84cf087faf56ULL:
        case 0xfe0b737114740d82ULL: case 0x63ebf3049cfac24eULL:
            return true;
        default:return false;
        }
    };
    if(busy && !isMovie && (std::any_of(b.begin(),b.end(),vacuumSheet) ||
                            std::any_of(t.begin(),t.end(),vacuumSheet))){
        mode="resultats_aspirateur";
        constexpr Box loot{228,50,192,144};
        panel(loot,4);
        item("collecte",lower,loot,false);
        return;
    }
    // Both companion panels use the whole touch screen. The illustrated
    // buttons cross the usual row 207 split, and "None" is a touch choice,
    // not the generic A key. Preserve the original pointer and prompts.
    const bool companion=!isMovie && std::any_of(b.begin(),b.end(),[](const auto& a){
        if(a.perspective || a.width!=512 || a.height!=512)return false;
        switch(a.hash){
        // attend_d00 and attend_d01, including the shared fallback sheets.
        case 0xe50133cf0bf12fd7ULL: case 0x904c21217b450391ULL:
        case 0x18778e32ccde596cULL: case 0x48c8e95cab29d68aULL: // EN
        case 0x08acba03eb72adcaULL: case 0x0d39dac2f7812809ULL: // FR
        case 0xf56b517b2fc8f657ULL: case 0xeaa4d5b7dd3efc12ULL: // DE
        case 0x639a4f1d305de0d9ULL: case 0xbf2ecaad0ba56673ULL: // IT
        case 0x3223f89931558a86ULL: case 0x9872234416fb25abULL: // ES
            return true;
        default:return false;
        }
    });
    if(companion){
        mode="compagnon";
        ramp(whole,{92,75,170,255},{152,203,246,255});
        ramp({0,128,428,112},{232,243,255,0},{239,250,247,241});
        constexpr Box preview{6,65,196,110},controls{210,40.5f,212,159};
        panel(preview,5);
        quad(top,whole,preview,false,5);
        panel(controls,3);
        item("compagnon",lower,controls,false);
        return;
    }
    if(isMovie && !paused && std::any_of(t.begin(),t.end(),composition::stacked_movie)){
        mode="generique";
        const bool lowerPlane=movie(b);
        credits(true,lowerPlane);
        target("credits",lower,whole,BTN_A);
        // Where the original player uses the other display for lyrics,
        // keep both verses beside the moving credits. Render the original
        // text rows at a common scale, away from the join and the picture.
        if(!lowerPlane && !scene.lines.empty() && has_text(b)){
            auto rows=scene.lines;
            std::sort(rows.begin(),rows.end(),[](auto& a,auto& z){return a.y0<z.y0;});
            float rowHeight=0,maxWidth=0;
            for(auto& line:rows){
                maxWidth=std::max(maxWidth,line.x1-line.x0);
                rowHeight=std::max(rowHeight,line.y1-line.y0);
            }
            if(rows.size()<=16 && rowHeight<=32 && maxWidth>0){
                const size_t split=(rows.size()+1)/2;
                const float k=std::min(.51f,98.f/(maxWidth+4.f));
                const float pitch=(rowHeight+6)*k;
                for(size_t col=0;col<2;col++){
                    size_t start=col?split:0,end=col?rows.size():split;
                    if(end<=start)continue;
                    float cx=col?371.f:57.f;
                    float y=120-pitch*(end-start)*.5f;
                    rect({cx-53,y-5,106,pitch*(end-start)+10},{8,14,43,173},5);
                    for(size_t j=start;j<end;j++){
                        const auto& l=rows[j];
                        float x=std::max(0.f,l.x0-2),t0=std::max(0.f,l.y0-1.5f);
                        Box source{x,t0,std::min(320.f,l.x1+2)-x,std::min(240.f,l.y1+1.5f)-t0};
                        Box dst{cx-source.w*k*.5f,y+(pitch-source.h*k)*.5f,source.w*k,source.h*k};
                        quad(fg?fg:bottom,source,dst,fg!=nullptr);
                        y+=pitch;
                    }
                }
            }
        }
        return;
    }
    if(!busy) {
        // A stand-alone system notification is the only layer over two
        // black LCDs. Carry the game's diamond motif across the window,
        // keeping the banner, type and animated arrow at their full scale.
        if(dialog && has_text(t) && has(t,INFO) &&
           std::all_of(t.begin(),t.end(),[](auto& a){return !a.hash || a.hash==INFO || a.hash==WIN || writing(a);})){
            for(const auto& a:t){
                if(a.hash!=INFO || a.x0>1 || a.x1<427 || a.y0<20 || a.y1>219)continue;
                mode="notification";
                const float y0=a.y0-2.f,y1=a.y1+4.f;
                ramp(whole,{27,68,146,255},{41,148,204,255});
                // Keep all UI at the original 428 x 240 composition scale.
                std::vector<SDL_Vertex> mesh;
                mesh.reserve(2200);
                for(int j=0;j<=15;j++){
                    float y=16.f*j;
                    if(y>y0+12 && y<y1-12)continue;
                    float size=std::min(7.f,std::abs(120.f-y)*.058f);
                    for(int i=0;i<15;i++){
                        float x=32.f*i + ((j&1)?16.f:0.f);
                        SDL_FColor shade={.77f,.96f,1.f,.11f};
                        SDL_Vertex n{{x,y-size},shade,{}},e{{x+size,y},shade,{}};
                        SDL_Vertex w{{x-size,y},shade,{}},south{{x,y+size},shade,{}};
                        mesh.insert(mesh.end(),{n,e,w,w,e,south});
                    }
                }
                SDL_RenderGeometry(r,nullptr,mesh.data(),int(mesh.size()),nullptr,0);
                rect({0,y0-1.6f,428,y1-y0+3.2f},{241,248,255,255});
                rect({0,y1,428,1.5f},{14,39,92,178});
                ramp({0,y1+1.5f,428,7},{10,25,62,99},{10,25,62,0});
                quad(top,{0,y0,428,y1-y0},{0,y0,428,y1-y0});
                break;
            }
        }
        if(dialog)target("lire",{0,0,320,240},whole,BTN_A);
        return;
    }
    auto key=[&](const char* role,Box hit,Box art,Box dst,uint32_t code){
        if(fg){
            // The B/A/Y/X sprites are open at the bottom of their atlas
            // cell. Complete the capsule below the original legend. Keep
            // the hit map independent of the out-of-bounds source region.
            if(art.h>36) {
                const bool disabled=code==BTN_X && std::any_of(b.begin(),b.end(),[&](const auto& a){
                    return a.hash==CHOICE && a.count==30 && a.y0>207 && a.x0>=art.x-.5f && a.x0<=art.x+5;
                });
                const SDL_Color rim=disabled?SDL_Color{27,41,83,255}:code==BTN_B?SDL_Color{182,120,31,255}:
                    code==BTN_A?SDL_Color{206,32,31,255}:
                    code==BTN_Y?SDL_Color{33,125,85,255}:SDL_Color{55,90,178,255};
                const SDL_Color wash=disabled?SDL_Color{99,103,121,255}:code==BTN_B?SDL_Color{250,237,196,255}:
                    code==BTN_A?SDL_Color{255,211,202,255}:
                    code==BTN_Y?SDL_Color{192,240,211,255}:SDL_Color{210,221,255,255};
                art.y+=1.24f;art.w-=4.2f;art.h=31.5f;
                dst.w-=2;dst.x+=1;
                Box edge=dst;edge.h-=1.4f;
                rect({dst.x+.6f,dst.y+1.6f,edge.w,edge.h},{19,22,44,74},14);
                rect(edge,rim,14);
                rect({edge.x+2.7f,edge.y+1.1f,edge.w-5.4f,edge.h-3.45f},wash,12.4f);
                quad(fg,art,{dst.x,dst.y,dst.w,25.25f},true,11.3f);
            }else quad(fg,art,dst,true,10.5f);
            target(role,hit,dst,code);
        }else item(role,hit,dst,false,4,code);
    };
    auto battleBack=[&](const char* role,Box dst){
        // Battle artwork has just the left 60 columns and no rounded
        // bottom. Sample its label inside a complete raised button.
        float k=dst.w/41.25f;
        rect({dst.x+.4f,dst.y+.9f,dst.w,dst.h},{12,15,39,113},dst.h*.5f);
        rect(dst,{180,118,29,255},dst.h*.5f);
        Box face{dst.x+k*2.35f,dst.y+k*.74f,dst.w-k*4.7f,dst.h-k*3.1f};
        rect(face,{250,231,173,255},face.h*.5f);
        quad(bottom,{.23f,208.65f,54.1f,31.02f},face,false,face.h*.46f);
        target(role,{0,208,60,32},dst,BTN_B);
    };
    auto corners=[&](bool center=false,bool clearMiddle=false){
        bool fullLeft=false,fullRight=false;
        for(auto& a:b){
            if(a.hash!=CHOICE || a.y0<201 || a.y0>219)continue;
            if(a.x0<0 && a.x1<=71 && a.y1>=240)fullLeft=true;
            if(a.x0>=250 && a.x1>320 && a.y1>=240)fullRight=true;
        }
        key("retour",{0,208,64,32},fullLeft?Box{-8,207,72,38}:Box{0,208,64,32},
            {5,207,56,29.56f},BTN_B);
        key("choisir",{260,208,60,32},fullRight?Box{260,207,72,38}:Box{260,208,60,32},
            {367,207,56,29.56f},BTN_A);
        if(center){
            bool y=has(b,0x9b914890bc6e6271ULL),x=has(b,0xa9ccb31d8790d3ebULL);
            if(y)key("deplacer",{64,209,98,31},{64,211,98,38},{clearMiddle?65.f:x?132.f:175.f,207,77,29.86f},BTN_Y);
            if(x)key("changer",{162,209,98,31},{162,211,98,38},{clearMiddle?286.f:y?219.f:175.f,207,77,29.86f},BTN_X);
        }
    };
#include "quest_layout.inc"
    bool dimmed=std::any_of(b.begin(),b.end(),fullTint);
    // The reticle and the scanner instructions share the QR sheet. Some
    // editions localize the atlas, so match the paired geometry as well.
    const bool scanner=std::any_of(t.begin(),t.end(),[&](const auto& a){
        return a.width==32 && a.height==256 && a.count==24 && std::abs(a.y0-24)<1 && std::abs(a.y1-216)<1 &&
            std::any_of(b.begin(),b.end(),[&](const auto& q){
                return q.hash==a.hash && q.count==54 && q.x0>31 && q.x0<33 && q.y0>55 && q.y1<171;
            });
    });
    if((scanner || (has(t,0xf308f4b48ecf6022ULL) && has(b,0xf308f4b48ecf6022ULL))) && !dimmed){
        mode="qr_code";
        ramp(whole,{124,98,199,255},{223,246,253,255});
        quad(bottom,{0,0,320,24},{0,0,428,32});
        const Box preview{7,55,192,132}, message{209,73,213,94.1f};
        panel(preview,5);
        quad(top,{39.45f,0,349.1f,240},preview,false,5);
        quad(bottom,{32,56,258,114},message,false,5);
        key("retour",{0,208,64,32},{-8,207,72,38},{6,204,56,29.56f},BTN_B);
        return;
    }
    // D-Link is a modal wheel drawn over the still active street map.
    // The full-screen MAP draw clears the replay, so only use the wheel
    // and its own guide here. Leave the actual selection to the game.
    if(has(b,MAP) && has(b,0x2f30054b9e2b35dcULL) &&
       std::any_of(b.begin(),b.end(),[](const auto& a){
           return a.hash==MAP && a.y0>25 && a.y1<185 && a.x0>60 && a.x1<260 && a.count==36;
       })){
        mode="d_link";
        const Box src{66,24,188,168},dst{294,60,130.66f,116.76f};
        if(fg){
            rect({307,67,104,104},{16,15,38,127},52);
            quad(fg,src,dst,true);
        }else{
            panel(dst,9);quad(bottom,src,dst,false,9);
        }
        // Keep the original three-way geometry and focus ring even for
        // tools not yet unlocked. Pressing A still runs the focused tool.
        target("outils",src,dst);
        for(const auto& a:b){
            if(a.hash!=MAP || a.count!=36 || a.x0<62 || a.x1>258 || a.y0<25 || a.y1>185)continue;
            const float x=a.x0+24,y=a.y0+24;
            const bool focus=std::any_of(b.begin(),b.end(),[&](const auto& ring){
                return ring.hash==0x03fae270988e21b2ULL && ring.x0<x && ring.x1>x && ring.y0<y && ring.y1>y;
            });
            target(x<135?"outil_gauche":x>185?"outil_droit":"outil_haut",
                   {x-2,y-2,4,4},{dst.x+(x-66)*.695f-19,dst.y+(y-24)*.695f-19,38,38},focus?BTN_A:0);
        }
        key("retour",{0,208,64,32},{-8,207,72,38},{327,169,56,29.56f},BTN_B);
        return;
    }
    // Blasters T uses a common two-part skin, even in the equipment,
    // preparation, shop and storage submenus. Test the skin before more
    // generic inventory and confirmation rules: they reuse numerous tiles.
    const bool camp=has(b,0x25d1b7ae3ce79e90ULL) && has(b,0x9324a910b53f7fc5ULL);
    const bool order=has(b,0x24376419d4a5ec31ULL);
    const bool skin=has(b,0xff5c875bd08dfb5aULL) || has(b,0x155fb6f91bdc88c5ULL) ||
        (has(t,0x284a6e9205d324b2ULL) && has(b,0xadcdb6228bef46c2ULL));
    const bool drill=has(b,0x14a37ca8b8844478ULL);
    const bool cleaner=has(b,0x578fba1b7d7d2aabULL);
    const bool results=has(b,0xbe5a2c79c47ed8ccULL) && has(b,0x1fe82c4bd07539afULL);
    const bool raid=has(b,0x8667e308ebd3498cULL) && !skin;
    const bool blasterPage=drill || cleaner || skin || order || has(b,0xcc9dba14067279aeULL) ||
        has(b,0x4460326a4586de89ULL) || has(b,0xbc4cc9f1076e05c6ULL) ||
        has(b,0x02d736442e8f9568ULL) || results; // The star background alone also appears after regular battles.
    if((camp || raid || blasterPage) && !isMovie){
        if(dialog && !info && !answer_count){
            mode="blasters_dialogue";
            target("lire",lower,whole,BTN_A);
            return;
        }
        if(camp && !skin && !info && !dimmed){
            mode="blasters_camp";
            // Match the camp model itself (not a localized title). Reject
            // its smaller face/arm calls, unrelated quest icons and distant actors.
            for(const auto& actor:t){
                if(actor.hash!=0xe350d8631d71228bULL || !actor.perspective || actor.count<2000)continue;
                float cx=(actor.x0+actor.x1)*.5f, h=actor.y1-actor.y0;
                if(!(h>68 && h<108 && actor.x1-actor.x0>35 && actor.x1-actor.x0<90))continue;
                const auto mark=std::find_if(t.begin(),t.end(),[&](const auto& m){
                    return m.perspective && m.width==512 && m.height==512 && m.format==13 && m.count==6 &&
                        m.x1-m.x0>9 && m.x1-m.x0<66 && m.y1-m.y0>8 && m.y1-m.y0<65 &&
                        std::abs(.5f*(m.x0+m.x1)-cx)<21 && m.y1>actor.y0-40 && m.y1<actor.y0+28;
                });
                const float dx=cx-214.f, dy=(140.f-actor.y1)*1.4f;
                const float distance=std::hypot(dx,dy);
                if(mark==t.end() && !(distance<57.f && distance>6.f))break;
                const Box body{actor.x0,actor.y0,actor.x1-actor.x0,h};
                if(mark!=t.end()){
                    target("coach",lower,body,BTN_A);
                    target("coach_go",lower,{mark->x0,mark->y0,mark->x1-mark->x0,mark->y1-mark->y0},BTN_A);
                }else{
                    // A small A hint while the character still needs to face
                    // the coach. Use the existing action binding, never a menu.
                    const float x=std::max(185.f,cx), y=std::max(15.f,actor.y0-14.f);
                    const Box badge{x-10,y-10,20,20};
                    rect(grow(badge,1.8f),navy,12);
                    rect(grow(badge,1),cream,11);
                    rect(badge,{195,40,52,255},10);
                    SDL_Vertex v[10]{};
                    constexpr float a[][2]={{-6,5},{-3,5},{-1,-6},{1,-6},{3,5},{6,5},
                                              {-3,0},{3,0},{-3,2.4f},{3,2.4f}};
                    for(int i=0;i<10;i++){v[i].position={x+a[i][0],y+a[i][1]};v[i].color={1,1,1,1};}
                    const int idx[]={0,1,2,2,1,3,2,3,4,3,4,5,6,7,8,7,8,9};
                    SDL_RenderGeometry(r,nullptr,v,10,idx,18);
                    target("coach_face",lower,body,BTN_A);
                    target("coach_a",lower,grow(badge,3),BTN_A);
                }
                break;
            }
            // Keep the character, GO marker and scrolling objective unobstructed.
            // Each row is a complete localized strip including gear and stats.
            constexpr Box roster{300,94,121.6f,76};
            panel(roster,4);
            quad(bottom,{0,0,320,200},roster,false,4);
            for(int i=0;i<4;i++)
                target("membre",{0,50.f*i,320,50},{300,94+19.f*i,121.6f,19});
            const Box play{311,174,99,19};
            if(fg)quad(fg,{63,207,200,38},play,true,9.5f);
            else quad(bottom,{64,208,198,32},play,false,9);
            target("cooperation",{67,209,187,30},play);
            return;
        }
        if(camp && !skin && dimmed && !info && !answer_count && !has(b,LIST)){
            mode="blasters_attente";
            if(has(t,INFO))target("lire",lower,whole,BTN_A);
            return;
        }
        if(raid && dimmed && !info && !answer_count && !has(b,LIST) &&
           std::none_of(b.begin(),b.end(),[&](const auto& a){return a.hash==WIN && !fullTint(a);})){
            mode="blasters_fin";return;
        }
        if(raid && !dimmed && !info && !has(b,WIN) && !has(b,LIST)){
            mode="blasters_raid";
#include "stage_hud.inc"
            return;
        }
        // Use the entire live touch surface for complex subpages, including
        // drag & drop, nested choices, settings, and end-of-raid reports.
        // Never reconstruct a full dialog by stacking transparent glyphs.
        const bool prompt=info && dimmed && std::count_if(b.begin(),b.end(),[](const auto& a){
            return a.hash==WIN && a.y0>=158 && a.y0<=161 && a.y1>203 &&
                (std::abs(a.x0-49)<1 || std::abs(a.x0-177)<1);
        })==2;
        const auto notice=std::find_if(b.begin(),b.end(),[](const auto& a){
            return a.hash==INFO && a.x0<=0 && a.x1>=320 && a.y0>30 && a.y1<199;
        });
        const bool campBag=skin && dimmed && !prompt && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xc3ba9f54f78621d0ULL && a.x0>174 && a.x0<177 && a.y0>23 && a.y0<27;
        });
        const bool banner=!dimmed && ((skin && has(b,0x155fb6f91bdc88c5ULL)) || drill || cleaner);
        const bool device=drill || cleaner;
        const bool footer=(banner || campBag) && has(b,0x6122bdaaa5aa67e4ULL) && has(b,0x0f375d75c302b02dULL);
        const bool hint=footer && order && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==CHOICE && a.y0>=176 && a.y0<=180 && a.x0<1 && a.x1>=319;
        });
        const bool pack=raid && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xc3ba9f54f78621d0ULL && a.x0>174 && a.x0<177 && a.y0>23 && a.y0<27;
        });
        const bool pausedRaid=raid && !prompt && !pack && std::any_of(b.begin(),b.end(),[](const auto& a){
            return a.hash==WIN && a.x0>=8 && a.x0<11 && a.y0>185 && a.y1>234;
        });
        mode=campBag?"blasters_stock":drill?"d_link_foreuse":cleaner?"d_link_aspirateur":prompt?"blasters_confirmation":raid?(pack?"blasters_sac":has(b,LIST)?"blasters_reglages":"blasters_pause"):
            order?(hint?"blasters_depart":"blasters_donjons"):has(b,0xd1addca40d674f1cULL)||has(t,0xd1addca40d674f1cULL)?
            "blasters_coffre":has(b,0xcc9dba14067279aeULL)?"blasters_equipe":"blasters_menu";
        if(!raid && dimmed && notice!=b.end() && !prompt && !answer_count && !pausedRaid && !pack && !campBag){
            mode="blasters_message";
            const float topY=notice->y0, height=std::min(240.f-topY,notice->y1-topY+5);
            ramp(whole,{129,72,49,255},{55,32,65,255});
            panel({7,60,214,120});quad(top,whole,{7,60,214,120},false,5);
            const Box box{229,120-height*.3f,192,height*.6f};
            panel(box);quad(bottom,{0,topY,320,height},box,false,5);
            target("lire",lower,whole,BTN_A);
            return;
        }
        if(results && prompt){
            mode="blasters_sauvegarde";
            ramp(whole,{129,72,49,255},{55,32,65,255});
            panel({86,54,256,86.4f});
            quad(bottom,{0,48,320,108},{86,54,256,86.4f},false,5);
            for(float x:{48.f,176.f}){
                const Box dst{86+x*.8f,148,80,40};
                if(fg)quad(fg,{x,158,100,50},dst,true);
                else quad(bottom,{x,158,100,50},dst,false,6);
                target("sauvegarder",{x+6,163,86,35},dst);
            }
            return;
        }
        const SDL_Color dark{45,27,42,255},gold{255,192,60,255};
        ramp(whole,(raid || device)?SDL_Color{38,107,142,255}:SDL_Color{127,71,61,255},
                   (raid || device)?SDL_Color{29,44,85,255}:SDL_Color{63,34,72,255});
        std::vector<SDL_Vertex> field;
        field.reserve(20*32*6);
        for(int j=0;j<20;j++){
            for(int i=0;i<32;i++){
                const float cx=14.f*i+(j%2)*7.f,cy=14.f*j;
                SDL_FColor shade{1.f,.82f,.42f,.06f};
                SDL_Vertex pattern[4]={{{cx,cy-3},shade,{}},{{cx+3,cy},shade,{}},
                    {{cx,cy+3},shade,{}},{{cx-3,cy},shade,{}}};
                const int tris[]={0,1,2,0,2,3};
                for(int k:tris)field.push_back(pattern[k]);
            }
        }
        SDL_RenderGeometry(r,nullptr,field.data(),int(field.size()),nullptr,0);
        if(banner){
            rect({0,0,428,24},dark);
            // Expand a neutral column between the title and counter.
            // Neither the right-hand level nor the left title is scaled.
            constexpr float seam=168;
            quad(bottom,{0,0,seam,24},{0,0,seam,24});
            quad(bottom,{seam,0,1,24},{seam,0,108,24});
            quad(bottom,{seam,0,320-seam,24},{seam+108,0,320-seam,24});
            rect({0,24,428,1.1f},gold);
            target("entete",{0,0,seam,24},{0,0,seam,24});
            target("entete",{seam,0,320-seam,24},{seam+108,0,320-seam,24});
        }
        auto pane=[&](Box box){
            rect(grow(box,2.1f),dark,6);
            rect(grow(box,1.35f),gold,5.25f);
            rect(grow(box,.7f),cream,4.7f);
        };
        const float middle=footer?(hint?103.f:113.f):banner?132.f:120.f;
        const Box detail{7,middle-60,214,120};
        pane(detail);quad(top,whole,detail,false,4);
        const float y=prompt?48.f:banner?24.f:0.f,end=prompt?157.f:pausedRaid?185.f:hint?178.f:footer?207.f:240.f;
        const Box view{229,(prompt?106.f:pausedRaid?101.f:middle)-(end-y)*.3f,192,(end-y)*.6f};
        pane(view);
        item("commandes",{0,y,320,end-y},view,false,4);
        if(pausedRaid){
            for(const auto& a:b){
                if(a.hash!=WIN || a.y0<186 || a.y0>190 || a.y1<235 || a.x1-a.x0<95)continue;
                const Box dst{229+a.x0*.6f,163,59,30};
                item("pause_action",{a.x0,186,98,50},dst,true,6);
            }
        }
        if(prompt){
            // Preserve the question, but lift the two actual options out
            // of the dimmed lower menu. No old commands can receive input.
            if(fg){

                for(float x:{48.f,176.f}){
                    const Box dst{229+x*.6f,146,60,30};
                    quad(fg,{x,158,100,50},dst,true);
                    target("reponse",{x+6,163,86,35},dst);
                }
            }else{
                item("reponses",{0,157,320,51},{229,142,192,30.6f},false,3);
            }
        }
        if(hint){
            const Box tip{60,173,308,23};
            rect(grow(tip,1),dark,12.5f);
            rect(tip,cream,11.5f);
            if(fg)quad(fg,{0,181,320,24},tip,true,11.5f);
            else quad(bottom,{0,181,320,24},tip,false,11.5f);
        }
        if(footer){
            rect({0,202,428,38},{32,17,43,127});
            rect({0,202,428,.65f},{245,171,83,214});
            corners(true);
        }
        return;
    }

    constexpr uint64_t FIGHT=0xe0a19bcd9134d166ULL, POWER=0x7ebea3b3af44c633ULL;
    if(has(b,0xadbb65589330db28ULL)&&!has(b,0x25ff74b4ee7f1a27ULL)){
        mode="transition_resultats";return;
    }
    if(has(b,0x25ff74b4ee7f1a27ULL) && has(t,0x433bf7ccb1795772ULL) && !dimmed){
        mode="recompenses";
        // Keep the entire earnings row clear and give the item strip its own space.
        rect({238,46,184,130},{255,255,225,96},7);
        item("experience",{0,2,320,63},{240,48,180,35.44f});
        item("argent",{0,65,320,63},{240,86,180,35.44f});
        item("objets",{0,128,320,80},{240,124,180,45});
        target("avancer",lower,whole,BTN_A);
        if(has(b,CHOICE))key("accepter",{260,208,60,32},{260,207,72,38},{367,207,56,29.56f},BTN_A);
        return;
    }
    if(has(b,FIGHT) && (dialog||dimmed) && !info && !has(b,POWER)){
        mode="cours_combat";
        target("avancer",lower,whole,BTN_A);
        return;
    }
    // Reserve the entire left meter, including the flame above the fill.
    // Only the boss HUD draws this tall frame, independent of remaining HP.
    const bool bossMeter=has(b,FIGHT) && std::any_of(t.begin(),t.end(),[](const auto& a){
        return !a.perspective && a.hash==0xc9cf23302b59d8baULL &&
               a.x0>=0 && a.x0<10 && a.x1<=30 && a.y0<45 && a.y1>=150;
    });
    const float inset=bossMeter?26.f:0.f;
    // Once the upper LCD switches from health gauges to the move animation,
    // the lower spell still fades over several frames. Do not cover the
    // animation or accept an extra gesture during that outgoing transition.
    if(has(b,FIGHT) && has(b,POWER) && !has(t,0xc9cf23302b59d8baULL) && !dialog && !info){
        mode="attaque";
        return;
    }
    const bool cleanse=has(b,composition::purify) && !dimmed;
    if((cleanse || has(b,POWER)) && !dialog && !info){
        // The first fading frames are still a composite of two pages.
        // In particular, "Choose a Yo-kai!" and the old B button must not
        // be sampled inside the spell field or accept a second selection.
        if(!std::any_of(b.begin(),b.end(),composition::spell_label) &&
           !std::any_of(b.begin(),b.end(),composition::clean_level) &&
           std::count_if(b.begin(),b.end(),[](auto& a){return a.hash==0x6122bdaaa5aa67e4ULL &&
            a.x0<2 && a.x1>40 && a.y0>205 && a.y1>=239;})>1){
            mode="ouverture_geste";
            return;
        }
        mode=cleanse?"purification":"charge";
        // Clip the interactive spell to its hexagonal field. Spin, trace and
        // tap all use one continuous projection, including the spaces between marks.
        constexpr float k=.61f;
        const Box dst{7+inset,46,256*k,207*k};
        constexpr float hx[6]={81,239,288,239,81,32};
        // For the slot attack a large red Stop button starts at row 200.
        // Leave those rows out of the spell and display the complete button once.
        const bool slots=!cleanse && std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==POWER &&
            a.count==18 && a.x0<=1 && a.x1>318 && a.y0>198 && a.y0<202 && a.y1>=239;});
        const float by=slots?199.f:207.f;
        const float hy[6]={0,0,104,by,by,104};
        constexpr int edges[12]={0,1,2,0,2,3,0,3,4,0,4,5};
        auto hexagon=[&](float f, SDL_Texture *texture, SDL_FColor color){
            SDL_Vertex v[6]{};
            for(int i=0;i<6;i++) {
                v[i]={{dst.x+k*(128+(hx[i]-160)*f),dst.y+k*(103.5f+(hy[i]-103.5f)*f)},
                      color,{hx[i]/320,hy[i]/240}};
            }
            SDL_RenderGeometry(r,texture,v,6,edges,12);
        };
        hexagon(1.055f,nullptr,{.12f,.09f,.21f,1});
        hexagon(1.028f,nullptr,{1,.94f,.7f,1});
        SDL_SetTextureBlendMode(bottom,SDL_BLENDMODE_NONE);
        hexagon(1,bottom,white);
        target(cleanse?"purifier":"geste",{32,0,256,207},dst);
        const bool closed=std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==POWER &&
            a.x0>47 && a.x0<62 && a.y0>116 && a.x1>258 && a.y1<202;});
        if(!closed){
            // Preserve the exact instruction drawn by the game and its evolving
            // progress area. The corner hint is outside the charging gesture.
            for(auto &a:b)if(composition::spell_label(a)){
                const float h=(a.y1-a.y0)*composition::label_ratio(a);
                const float natural=std::clamp((a.x1-a.x0)*.76f,68.f,86.f);
                // The blue battle caption slides in from above. Its small
                // type ends at y=20. Keep the gesture above the hexagon
                // (first margin at 42.55), below the entire moving line.
                float clearance=0;
                for(auto& row:t)if(row.hash==0xc9cf23302b59d8baULL && row.count==6 &&
                    !row.perspective && row.x0<1 && row.x1>425 && row.y0<=1 && row.y1>0 && row.y1<=35)
                    clearance=std::max(clearance,std::clamp(row.y1-11.45f,0.f,21.65f));
                const float ratio=(h+2.f)/60.16f;
                const float w=std::min(natural,(41.8f-clearance)/ratio);
                const float height=w*ratio;
                const Box label{85+inset-w*.5f,std::max(clearance,22-height*.5f),w,height};
                quad(fg?fg:bottom,{258.84f,fg?-22.f:0.f,60.16f,h+2.f},label,fg!=nullptr,3);
            }
            if(has(b,0x6122bdaaa5aa67e4ULL))
                battleBack("annuler",{8+inset,177,44.4f,23.68f});
            if(cleanse){
                for(auto& a:b)if(composition::clean_level(a)){
                    const float w=a.x1-a.x0,h=a.y1-a.y0;
                    const Box src=fg?Box{5.f,-22.6f,2.f+.62f*w,2.f+.62f*h}:Box{a.x0,a.y0,w,h};
                    const Box badge{65.5f+inset,177.f,23.2f*src.w/src.h,23.2f};
                    if(fg || (a.x0>=0 && a.x1<=320))quad(fg?fg:bottom,src,badge,fg!=nullptr,3);
                }
            }else if(slots){
                const Box btn{63+inset,177,79.48f,23.68f};
                rect({btn.x,btn.y+1,btn.w,btn.h},{24,13,48,125},11.84f);
                item("stop",{92.85f,200.20f,134.3f,39.6f},btn,false,11.84f);
            }else item("progression",{61,209,255,31},{54+inset,181,108,13.13f},false,4);
        }
        return;
    }
    if(has(b,FIGHT) && !info && !dimmed) {
        if(std::any_of(b.begin(),b.end(),composition::pin_board) &&
           std::any_of(b.begin(),b.end(),composition::pin_key)){
            mode="ciblage";
            for(const auto& a:t){
                float w=a.x1-a.x0,h=a.y1-a.y0;
                if(!a.perspective && a.hash==0xc9cf23302b59d8baULL && a.count==42 &&
                   w>=46 && w<=68 && std::fabs(w-h)<.4f){
                    aimX=(a.x1+a.x0)*.5f;aimY=(a.y1+a.y0)*.5f;canAim=true;
                }
            }
            // Direct pointing uses the full arena. The stylus represents a
            // relative motion, centred on the unobstructed touch area.
            if(canAim)target("viser",aiming,whole);
            battleBack("retour",{7,173.4f,45.375f,24.2f});
            Box unpin{58,172,78.72f,27.06f};
            if(fg)quad(fg,{112,211.45f,96,33},unpin,true,9.3f);
            else quad(bottom,{112,211.45f,96,28.5f},unpin,false,9.3f);
            target("retirer",{113,212,94,28},unpin,BTN_Y);
            return;
        }
        const bool start=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==FIGHT && a.x0>=62 && a.x0<68 && a.x1>=257 && a.y0>=55 && a.y0<67;
        });
        if(start){
            mode="preparation_combat";
            if(fg){
                // The stylus banner is flush left. Its bottom-right notch
                // borders the yellow Start button in the original sheet.
                quad(fg,{0,0,122,54},{0,148,73.2f,32.4f},true);
                quad(fg,{0,54,63,14},{0,180.4f,37.8f,8.4f},true);
            }else quad(bottom,{0,0,122,59},{0,148,73.2f,35.4f});
            item("combattre",{61,57,201,104},{152,142,100.5f,52});
            item("preparer",{80,169,164,54},{288,148.83f,116.44f,38.34f});
            return;
        }
        // Item choice covers a live board. Inspect the extra window before
        // looking for the buttons still drawn underneath it. Preserve the two
        // explanatory lines and the team's health on the main plane.
        const bool bag=has(b,0x81436f4e288e06d8ULL);
        const bool recipient=has(b,0x380b63254add15f9ULL) && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==FIGHT && a.x0<=1 && a.x1>=319 && a.y0<0 && a.y1>=36 && a.y1<=44;
        });
        if(bag || recipient){
            mode=bag?"objets_combat":"donner_objet";
            if(bag){
                const Box card{162,4,251.2f,160.14f};
                panel(card,7);
                // The selection ring and icons keep their shape. The header
                // is outside the touchable six by three grid.
                quad(bottom,{0,0,320,204},card,false,7);
                target("sac",{0,33,320,171},{162,29.905f,251.2f,134.235f});
                battleBack("retour",{159,168,42,22.4f});
                auto use=[&](const char* role,float x,float src,uint32_t button){
                    const Box dst{x,167,102,24.5f};
                    rect({x,168,102,24.5f},navy,12.5f);
                    rect(dst,button==BTN_A?SDL_Color{177,38,34,255}:SDL_Color{26,123,83,255},12.5f);
                    Box art{src+.4f,208.26f,130.3f,31.25f};
                    if(fg)quad(fg,art,dst,true,12.5f);
                    else quad(bottom,{src,209,std::min(320-src,130.f),30.9f},dst,false,12.5f);
                    target(role,{src,208,std::min(320-src,131.f),32},dst,button);
                };
                use("sur_adversaire",209,64,BTN_Y);
                use("sur_allie",317,200,BTN_A);
            }else{
                const Box prompt{149,6,271,16.75f};
                panel(prompt,5);
                quad(bottom,{0,0,320,19.65f},prompt,false,5);
                // Only the item extends below the title. Do not copy the
                // first row of the party a second time under the question.
                for(const auto& a:b)if(a.hash==0x380b63254add15f9ULL && a.y0<2 && a.x1-a.x0<=34){
                    const float size=(a.x1-a.x0)*prompt.w/320;
                    const float cx=prompt.x+(a.x0+a.x1)*.5f*prompt.w/320;
                    rect({cx-size*.5f-.6f,.55f,size+1.2f,size+1.2f},navy,size);
                    quad(bottom,{a.x0+.1f,0,a.x1-a.x0-.2f,31.9f},{cx-size*.5f,1.15f,size,size},false,size*.5f);
                }
                constexpr float scale=.744f;
                const Box zone{222,30,168*scale,170*scale};
                panel(zone,6);
                item("equipe",{76,19,168,170},zone,false,5);
                if(fg)for(const auto& a:b)if(composition::item_pointer(a)){
                    const auto w=a.x1-a.x0,h=a.y1-a.y0;
                    quad(fg,{185,-22,w*.62f,h*.62f},{zone.x+(a.x0-76)*scale,zone.y+(a.y0-19)*scale,w*scale,h*scale},true);
                }
                const Box bank{237,161,96,28.18f};
                rect(grow(bank,1),navy,6);
                item("reserve",{83,193,154,45.21f},bank,false,6);
                battleBack("retour",{158,164,45,24});
            }
            return;
        }
        if(has(t,0x3173eed7bcba6d64ULL)){
            mode="victoire";
            target("continuer",lower,whole,BTN_A);
            return;
        }
        bool buttons=std::any_of(b.begin(),b.end(),[](const auto& a){
            return a.hash==FIGHT && a.x0<1 && a.x1>=73 && a.x1<85 && a.y1>99 && a.y1<110;
        });
        if(buttons && !has(t,0xc9cf23302b59d8baULL)) {
            mode="attaque";
            return;
        }
        if(buttons) {
            const bool select=has(b,0x6122bdaaa5aa67e4ULL);
            mode=select?"choix_combat":"combat";
            battleFocus=-1;
            if(!select)for(auto& layer:b){
                const int cursor=composition::battle_cursor(layer);
                if(cursor>=0)battleFocus=cursor;
            }
            // A vertical step may need two native inputs. Highlight only the
            // requested command while the game crosses its original layout.
            // Keep battleFocus unmodified for controller feedback.
            int highlight=battleFocus;
            if(battleFocus>=0 && battleFocus!=4){
                if(battleGoal>=0 && battleGoal!=4)highlight=battleGoal;
                else if(battleReturn>=0 && !(battleFocus&1))highlight=battleReturn;
            }
            int actionIndex=0;
            // Rotate the four live slanted labels to horizontal. We keep the original
            // localized text, pulse and inactive tint, and use distinct touch targets.
            auto action=[&](const char* role,float cx,float cy,float sign,float y,float width){
                Box d{8+inset,y,55.5f,16.5f};
                rect({d.x-1.6f,y-.4f,d.w+3.2f,d.h+2.6f},{9,13,35,147},10);
                const bool focused=highlight==actionIndex++;
                rect(grow(d,focused?2.8f:1.5f),navy,11);
                if(focused)rect(grow(d,2.1f),{255,218,25,255},10.35f);
                rect(grow(d,.76f),cream,9);
                SDL_SetTextureBlendMode(bottom,SDL_BLENDMODE_NONE);
                shape(r,bottom,d,8.25f,[&](SDL_Vertex& v,float u,float f){
                    float along=(u-.5f)*width;
                    float across=(f-.5f)*25.9f;
                    float x=cx+.442f*along-sign*.897f*across;
                    float yy=cy+sign*.897f*along+.442f*across;
                    v.tex_coord={std::clamp(x/320,0.f,1.f),std::clamp(yy/240,0.f,1.f)};
                });
                target(role,{cx-9,cy-13,18,26},grow(d,2));
            };
            // The alternate right column shortens both green and blue labels.
            // Use the stable frame, not the flashing overlay or the ammo state.
            const bool blaster=std::any_of(b.begin(),b.end(),[](const auto& a){
                return !a.perspective && a.hash==FIGHT && a.x0>=260 && a.x0<=264 &&
                       a.x1>=318 && a.y0>=78 && a.y0<=82 && a.y1>=127 && a.y1<=134;
            });
            action("ame",35,48,-1,80,97);
            if(blaster)action("cible",279,37,1,103,75);
            else action("cible",284,47,1,103,93);
            action("purification",34,159,1,126,94);
            if(blaster)action("objets",279,174,-1,149,77);
            else action("objets",285,157,-1,149,94);
            if(blaster && !select){
                const Box gun{19.5f+inset,43,32.5f,28.8f};
                if(highlight==5){
                    rect(grow(gun,3.2f),navy,9.2f);
                    rect(grow(gun,2.6f),{255,218,25,255},8.6f);
                }
                panel(gun,6);
                quad(bottom,{272.5f,85,47.5f,42},gun,false,6);
                // Even a click on the rounded rim lands inside the native key.
                target("blaster",{283,97,22,17},grow(gun,2));
            }
            // The enemy map occupies the upper-right, the 3x3 board and bench sit
            // directly below it. Keep the centre and the bottom HP gauges free.
            Box grid{350,95,65,65.77f};
            panel(grid,5);
            item("formation",{76,19,168,170},grid,false,5);
            // In pre-battle preparation Back is also visible. The bench
            // remains interactive until the game prints a targeting prompt.
            if(!select || !has_text(b)){
                if(select){
                    mode="placement";
                    battleBack("retour",{303,168,39,20.8f});
                }
                Box bench{351,167,63,18.5f};
                rect(grow(bench,1),navy,6);
                item("reserve",{83,193,154,45.21f},bench,false,5);
            }else{
                Box label{253,169,162,20};
                rect(grow(label,1),navy,5);
                item("consigne",{61,211,256,29},label,false,5);
                battleBack("retour",{207,168,39,20.8f});
            }
            return;
        }
    }
    const bool dictionary=has(b,0xf423488490f43989ULL);
    const bool medals=has(b,0x50a019f8f64ae967ULL);
    const bool profile=has(t,0xd1be983d0ae74c6cULL);
    const bool team=has(t,0x6d9e9080cac72f84ULL);
    const bool inspecting=std::any_of(b.begin(),b.end(),[](auto& a){
        return a.hash==LIST && a.y0>=20 && a.y0<30 && a.x0>3 && a.x0<10 && a.x1>=310 && a.y1>200;
    });
    // A non-recruited entry has a second, wider notice over the viewer's
    // own full-screen tint. Treat its text as one modal, never as pieces of
    // the six view controls under it.
    const bool viewerMessage=inspecting && std::any_of(b.begin(),b.end(),[](auto& a){
        return a.hash==INFO && a.x0<-30 && a.x1>350 && a.y0>18 && a.y1<225;
    });
    if((dictionary||medals) && inspecting && !viewerMessage){
        mode="observation";
        // Model and medal stay at centre, leaving the full zoom distance clear.
        item("precedent",{31,28,30,25},{12,53,30,25},false,5,BTN_L);
        item("suivant",{260,28,30,25},{386,53,30,25},false,5,BTN_R);
        item("rotation_gauche",{28,97,88,61},{11,97,66,45.75f},false,8);
        item("rotation_droite",{204,97,88,61},{351,97,66,45.75f},false,8);
        item("zoom_avant",{117,61,86,63},{320,46,57.62f,42.21f},false,8);
        item("zoom_arriere",{117,133,86,63},{320,151,57.62f,42.21f},false,8);
        // Keep the entire height available to the feet of the 3D model,
        // even at maximum zoom. Group Reset and Medals with the side keys.
        corners(true,true);
        return;
    }
    if(has(b,PAD) && team && !dimmed){
        mode="applications_equipe";
        // The foreground already carries the localized logo's own contour.
        // Keep the daily counter and the complete money suffix in the ribbon.
        item("yo_kai_pad",{0,0,118,22},{212,1,77.88f,14.52f});
        item("disponibilite",{119,0,82,23},{291,1,54.12f,15.18f});
        item("portefeuille",{214,0,110,19},{348,1,77,13.3f});
        rect({263,28,112,16.8f},{39,29,79,134},8.4f);
        item("pages",{121,24,80,16},{285,29.6f,68,13.6f});
        item("gauche",{0,24,18,16},{268,29.9f,15,13.33f},true,0,BTN_L);
        item("droite",{302,24,18,16},{355,29.9f,15,13.33f},true,0,BTN_R);
        rect({209,39,1,131},{242,249,255,124});
        for(int j=0;j<2;j++){
            float x=j==0?12.f:20.f,srcY=j==0?40.f:110.f,y=j==0?55.f:113.f;
            target("glisser",{x,srcY,288,70},{221,y,196,49});
            for(int i=0;i<4;i++){
                float trim=(i==0&&j==0)?4.f:0.f, edge=(i==3&&j==1)?4.f:0.f;
                Box s{x+i*72.f+trim,srcY,72-trim-edge,70};
                item("application",s,{221+i*49.f+trim*.68f,y,s.w*.68f,47.6f});
            }
        }
        item("precedente",{0,85,16,46},{211,93,11,31.625f},true,0,BTN_L);
        item("suivante",{304,85,16,46},{417,93,11,31.625f},true,0,BTN_R);
        rect({72,183,284,22},{252,254,255,218},11);
        item("aide",{0,181,320,24},{76,184,276,20.7f});
        corners(true);
        return;
    }
    if(medals && team && !dimmed){
        mode="medailles";
        item("titre",{0,0,115,23},{307,3,111,22.2f});
        rect({209,39,1,131},{242,249,255,124});
        item("echanger",{85,24,155,33},{258,49,116.25f,24.75f});
        item("equipe",{28,57,132,113},{218,78,97.68f,83.62f});
        item("reserve",{161,57,132,113},{321,78,97.68f,83.62f});
        rect({72,183,284,22},{252,254,255,218},11);
        item("aide",{0,181,320,24},{76,184,276,20.7f});
        corners(true);
        return;
    }
    if(dictionary && !profile && !dimmed && !has(b,LIST)){
        mode="nouvelle_medaille";
        item("titre",{0,0,122,22},{7,4,112,20.2f});
        Box d{267,93,154,88.55f};
        panel(d,4);
        item("inscription",{0,23,320,184},d,false,4);
        target("continuer",lower,whole,BTN_A);
        return;
    }
    // A left-aligned formation has its own preset menu. Display both
    // previews intact, including the Save, Use and Auto Team submenus.
    const bool presets=medals && !dimmed && std::any_of(b.begin(),b.end(),[](const auto& a){
        return a.hash==0x50a019f8f64ae967ULL && a.x0>33 && a.x0<37 && a.x1>163 && a.x1<167 && a.y1>=199;
    });
    if(presets){
        mode="mes_equipes";
        ramp(whole,{40,32,83,255},{23,77,102,255});
        const Box details{6,58,204,122.4f},options{218,38,204,153};
        panel(details,5);
        quad(top,whole,details,false,5);
        panel(options,5);
        item("composition",lower,options,false,5);
        return;
    }
    if((dictionary||medals) && profile && !dimmed && !viewerMessage){
        const bool board=medals && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0x50a019f8f64ae967ULL && a.x0>=94 && a.x0<=97 && a.x1>222 && a.y1>=199;
        });
        const bool popup=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==LIST && a.x0>=188 && a.x0<192 && a.y0<26 && a.y1>135;
        });
        const bool list=has(b,LIST);
        const bool sort=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==LIST && a.x0>220 && a.y1<28;
        });
        mode=board?"formation":dictionary?(list?"recherche_medallium":"medallium"):"reserve";
        // The name, medal, bio, body and stats are vertex layers on the left.
        // Leave the original ledger, every slot and the scroll thumb addressable.
        // The name and stat strip is scaled to .717 on the GPU. Continue its
        // unprinted tail (x=304.4..305.8) to the edge of the wide frame, using
        // the live colours. Preserve the stroke's thickness as the arc descends.
        if(dictionary) {
            SDL_SetTextureBlendMode(top,SDL_BLENDMODE_BLEND);
            SDL_SetTextureAlphaModFloat(top,1.f);
            auto stripe=[&](float y,float h,bool hem) {
                shape(r,top,{305.5f,y,122.5f,h},0,[&](SDL_Vertex& v,float u,float f) {
                    v.position.y+=5.6f*u*(hem?1.f:f);
                    v.tex_coord={(304.4f+1.4f*u)/428.f,(y+h*f)/240.f};
                    if(hem)v.color.a=1.f-f*.04f;
                });
            };
            stripe(0,12.75f,false);
            stripe(12.75f,4.73f,true);
            item("titre",{0,0,119,21},{313.5f,.5f,111.5f,19.68f},true);
        } else {
            ramp({306.5f,0,121.5f,21.7f},{149,30,165,255},{56,23,76,255});
            item("titre",{0,0,119,21},{310,.5f,115,20.29f},true);
        }
        if(sort){
            item("ordre",{227,0,93,24},{287,37,83.7f,21.6f},false,5,BTN_Y);
        }else if(!board && !dictionary) {
            item("ordre",{114,0,93,23},{287,37,83.7f,20.7f},true,0,BTN_Y);
        }
        if(board) {
            if(popup){
                // The game's context menu originates on the last column.
                // Keep it to the right of the selected medal and in front of the grid.
                item("equipe",{91,24,99,180},{282,60,61.38f,111.6f});
                item("actions",{190,22,130,182},{343.38f,58.76f,80.6f,112.84f});

            }else{
                item("equipe",{90,24,140,181},{296,40,124.6f,161.09f});
            }
        }else{
            Box d{236,62,185,106.375f};
            if(dictionary && !list){
                panel(d,4);
                item("livre",{0,22,320,184},d,false,4);
            }else{
                rect(grow(d,2),{245,249,255,150},5);
                // The lower four pixels belong to the edge of the old
                // scrolling panel, including the line beneath the last row.
                item("liste",{0,26,320,178},{d.x,d.y+1.16f,d.w,102.91f},false,4);
            }
        }
        const bool teams=board && !popup && std::any_of(b.begin(),b.end(),[](const auto& a){
            return a.hash==0x50a019f8f64ae967ULL && a.count==36 && a.x0<=0 &&
                   a.x1>=70 && a.x1<=74 && a.y0>=154 && a.y1<=205;
        });
        if(teams){
            // At swap stations where the game actually
            // offers My Teams. Keep its original touch area and translated art.
            key("retour",{0,208,64,32},{-8,207,72,38},{6,207,56,29.56f},BTN_B);
            Box d{86,206,56,31};
            rect({86,207,56,30},{83,135,13,255},15);
            item("mes_equipes",fg?Box{-6,156,78,43}:Box{0,156,72,43},d,true,14);
            key("deplacer",{64,209,98,31},{64,211,98,38},{164,207,77,29.86f},BTN_Y);
            key("changer",{162,209,98,31},{162,211,98,38},{263,207,77,29.86f},BTN_X);
            key("choisir",{260,208,60,32},{260,207,72,38},{367,207,56,29.56f},BTN_A);
        }else corners(true);
        return;
    }
    // Pause menu: leave the large upper-screen pause legend unobstructed.
    if(paused && (!info||std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==WIN && a.x1-a.x0>260 && a.y0>45 && a.y0<133;}))){
        mode="pause";
        ramp({0,104,428,136},{7,11,26,0},{7,11,26,216});
        item("reprendre",{16,57,288,58},{120,142,188,37.86f});
        item("passer",{16,117,288,52},{120,181,188,33.94f});
        return;
    }
    // The two large portrait cards on the hero picker are distinct touch
    // controls. A button A over the whole page would pick the previous hero.
    if(info && has(b,0x4a81c897cb6c1861ULL) && has(b,0xd69531203f08d314ULL) &&
       !std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==INFO && a.y0>30 && a.y0<110;})){
        // Eyepo shares both hero atlases with the chapter picker. Its
        // services add an entire row above the portraits. When a switch
        // is pending the game draws a second, separate destination card.
        const bool switching=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xd69531203f08d314ULL && a.x0<0 && a.x1>320 && a.y0<12 && a.y1>150;
        });
        if(switching) {
            mode="changement";
            Box destination{219,46,201,109.29f};
            panel(destination,6);
            quad(bottom,{0,4,320,174},destination,false,6);
            item("revenir",{6,184,105,54},{227,167,78,40.11f},true,0,BTN_B);
            item("changer_heros",{214,184,105,54},{334,167,78,40.11f},true);
            return;
        }
        const bool checkpoint=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xd69531203f08d314ULL && a.x0<32 && a.y0>=16 && a.y1<70 && a.x1>142;
        });
        if(checkpoint) {
            mode="relais";
            // Diary and Swap Yo-kai use the original focus, not hardcoded
            // key presses. The top corners leave the speech bubble clear.
            key("retour",{0,208,64,32},{-8,207,72,38},{6,11,56,29.56f},BTN_B);
            key("choisir",{260,208,60,32},{260,207,72,38},{366,11,56,29.56f},BTN_A);
            item("journal",{20,19,140,48},{75,4,126,43.2f},true);
            item("medailles",{164,19,140,48},{227,4,126,43.2f},true);
            Box q{159,54,110,21};
            panel(q,10);
            rect(q,{240,250,255,255},10);
            quad(fg?fg:bottom,{108,70,104,15},{168,57.86f,92,13.27f},fg!=nullptr);
            // The "Playing as" tag extends above its portrait. Take the
            // strip on its own to keep the middle label out of the card.
            auto portrait=[&](const char* role,float x,float dx){
                constexpr float k=.75f;
                Box face{x,85,140,110};
                Box cut{dx,60,140*k,110*k};
                item(role,face,cut,true);
                for(const auto& a:b){
                    if(a.hash!=0xd69531203f08d314ULL || a.count!=6 || a.y0<65 || a.y0>80 ||
                       a.x0<x || a.x1>x+140 || a.y1<100 || a.y1>114)continue;
                    float left=a.x0-2,top=a.y0-2,width=a.x1-a.x0+4,h=85-top;
                    quad(fg?fg:bottom,{left,top,width,h},{dx+(left-x)*k,60-h*k,width*k,h*k},fg!=nullptr);
                }
            };
            portrait("garcon",20,11);
            portrait("fille",164,312);
            return;
        }
        mode="heros";
        Box q{130,6,168,30};
        panel(q,14);
        rect(q,{240,250,255,255},14);
        if(fg)quad(fg,{69,24,182,30},{144,9.5f,140,23.08f},true);
        else quad(bottom,{69,24,182,30},{144,9.5f,140,23.08f});
        item("garcon",{20,82,140,114},{4,79,90,73.29f},true);
        item("fille",{164,82,140,114},{334,79,90,73.29f},true);
        key("choisir",{260,208,60,32},{260,207,72,38},{357,200,64,33.78f},BTN_A);
        return;
    }
    if(choiceList){
        // The blue background of a conversation menu is shared with informational pages.
        // Discover the actual answers instead of relying on the dimensions of the backdrop.
        std::vector<Box> answers;
        for(auto& a:b)if(answer_cell(a)){
            float x=std::max(0.f,a.x0-3),y=std::max(0.f,a.y0-1);
            answers.push_back({x,y,std::min(320.f,a.x1+3)-x,std::min(240.f,a.y1+1)-y});
        }
        if(answers.size()>=2 && answers.size()<=5){
            mode="reponses";
            std::sort(answers.begin(),answers.end(),[](auto& a,auto& z){return a.y<z.y;});
            if(answers.size()==2 && has(t,0xc55f819da085349cULL)){
                mode="dejeuner";
                for(int i=0;i<2;i++){
                    const auto s=answers[i];
                    const float k=std::min(.60f,26.f/s.h),cx=i?313.f:115.f;
                    item("reponse",s,{cx-.5f*s.w*k,147.5f-.5f*s.h*k,s.w*k,s.h*k},true);
                    // The plate and its caption are one choice. The
                    // original touch lands in the centre of its row.
                    Box inner{s.x+.31f*s.w,s.y+.3f*s.h,.38f*s.w,.4f*s.h};
                    target(i?"tempura":"sushi",inner,{i?223.f:119.f,23,87,52});
                }
                return;
            }
            float h=0;
            for(auto& s:answers)h+=s.h+5;
            float k=std::min(expanded?.927f:.82f,(dialog?132.f:199.f)/h);
            float topY=(dialog?78.f:120.f)-h*k*.5f;
            float cx=214.f;
            if(dialog)for(const auto &a:t)if(a.hash==0xea9784a49cce8039ULL && a.y0>146 && a.y0<170){
                cx=(a.x0+a.x1)>428?166.f:262.f;
            }
            curtain(.25f);
            for(auto& s:answers){
                if(gift::showing){
                    // Ignore the edge of the exploration HUD outside native dialogue buttons.
                    const float rh=s.h-1;
                    Box row{19,s.y+.5f,284,rh};
                    if(s.x>19){row.y-=4;row.h+=4;}
                    Box dst{cx-.5f*row.w*k,topY+(row.y-s.y)*k,row.w*k,row.h*k};
                    item("reponse",row,dst,true,8);
                    auto slot=&s-answers.data();
                    auto id=slot<3 ? ((gift::icons.load()>>(8*slot))&255U) : 0U;
                    if(id && id<=175){
                        static SDL_Texture* atlas=nullptr;
                        static bool tried=false;
                        if(!tried){
                            tried=true;
                            std::ifstream input("sprites.rgba",std::ios::binary);
                            std::vector<unsigned char> data(32*32*175*4);
                            if(input.read(reinterpret_cast<char*>(data.data()),data.size())){
                                atlas=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,32*7,32*25);
                                if(atlas){
                                    SDL_UpdateTexture(atlas,nullptr,data.data(),32*7*4);
                                    SDL_SetTextureBlendMode(atlas,SDL_BLENDMODE_BLEND);
                                    SDL_SetTextureScaleMode(atlas,SDL_SCALEMODE_LINEAR);
                                }
                            }
                        }
                        if(atlas){
                            const float dim=27*k;
                            SDL_FRect src{float(((id-1)%7)*32)+.5f,float(((id-1)/7)*32)+.5f,31,31};
                            SDL_FRect targetIcon{dst.x+12*k,dst.y+(dst.h-dim)*.5f-2*k,dim,dim};
                            SDL_RenderTexture(r,atlas,&src,&targetIcon);
                        }
                    }
                }else item("reponse",s,{cx-s.w*k*.5f,topY,s.w*k,s.h*k});
                topY+=(s.h+5)*k;
            }
            return;
        }
    }
    const bool padSkin=std::any_of(b.begin(),b.end(),padWallpaper);
    if(has(b,DIARY) && (has(b,MENU) || padSkin) && !dimmed){
        mode="ecriture";
        item("journal_titre",{0,0,105,22},{42,17,101,21});
        Box warning{219,42,185,48};
        panel(warning,4);
        item("avertissement",{0,25,320,80},warning,false,4);
        Box question{219,96,185,48};
        panel(question,4);
        item("question",{0,109,320,82},question,false,4);
        item("oui",{45,191,106,49},{234,148,68,31.43f});
        item("non",{174,191,106,49},{321,148,68,31.43f});
        return;
    }
    if(info){
        mode="confirmation";
        if(has(b,NAME) && has(t,INFO))
            ramp({0,37,428,203},{255,223,187,255},{255,251,233,255});
        const composition::Layer *card=nullptr;
        for(auto& a:b)if(a.hash==INFO && a.x1-a.x0>200)card=&a;
        bool choices=std::any_of(b.begin(),b.end(),[](auto& a){return a.hash==WIN&&a.y0>135&&a.x1-a.x0>65&&a.x1-a.x0<122;});
        curtain(.49f);
        if(card && choices && card->y0>32 && card->y0<65){
            Box d{80,58,268,93};
            panel(d,7);
            item("texte",{0,card->y0+1,320,108},d,false,7);
            // The two button faces overlap the original card. Draw the faces alone on a transparent layer.
            item("oui",{46,157,105,52},{111,145,83,41.1f});
            item("non",{174,157,105,52},{234,145,83,41.1f});
        }else if(card && card->y0>=0 && card->y1<=240 && card->y1>card->y0+40) {
            float y=std::max(0.f,card->y0+1),h=std::min(240.f-y,card->y1-y-1);
            Box d{76,120-h*.43125f,276,h*.8625f};
            panel(d,6);
            item("information",{0,y,320,h},d,false,6,BTN_A);
        }else{
            Box d{94,30,240,180};panel(d);
            item("dialogue",lower,d,false,5);
        }
        return;
    }
    const bool captions=has_text(b) && std::all_of(b.begin(),b.end(),[](auto& a){return !a.hash || a.hash==WIN || writing(a);});
    if(isMovie||captions){
        if(movie(b)){
            // Synchronized end credits on a separate plane.
            mode="generique";
            credits();
            target("credits",lower,whole,BTN_A);
        }else if(has_text(b)){
            mode="sous-titres";
            // Long opening lyrics would obscure the action if the lower block
            // were copied intact. Preserve every line and its timing, closing
            // extra gaps and placing two stanzas along the same lower edge.
            auto rows=scene.lines;
            if(rows.size()>=3 && rows.size()<=12){
                std::sort(rows.begin(),rows.end(),[](auto& a,auto& z){return a.y0<z.y0;});
                bool split=rows.size()>=4, separate=false;
                size_t mid=(rows.size()+1)/2;
                float maxWidth=0,maxHeight=0,gap=0;
                for(size_t n=0;n<rows.size();n++){
                    auto& line=rows[n];
                    maxWidth=std::max(maxWidth,line.x1-line.x0+4);
                    maxHeight=std::max(maxHeight,line.y1-line.y0+3);
                    if(n){
                        float dy=line.y0-rows[n-1].y1;
                        if(dy>gap && std::abs(int(2*n)-int(rows.size()))<=2){
                            gap=dy;
                            if(dy>=24)mid=n;
                        }
                    }
                }
                separate=split && gap>20;
                if(maxHeight<27 && maxWidth>0){
                    float k=std::min(split?.75f:.86f,(split?191.f:345.f)/maxWidth);
                    size_t nrows=split?std::max(mid,rows.size()-mid):rows.size();
                    k=std::min(k,75.f/(float(nrows)*(maxHeight+3)));
                    float advance=(maxHeight+3)*k,total=nrows*advance;
                    ramp({0,214-total-16,428,total+42},{12,10,26,0},{9,12,25,206});
                    for(int col=0;col<(split?2:1);col++){
                        size_t first=col==0?0:mid, last=(col==0 && split)?mid:rows.size();
                        float w=0;
                        for(size_t j=first;j<last;j++)w=std::max(w,(rows[j].x1-rows[j].x0+4)*k);
                        float cx=split?(col==0?112.f:316.f):214.f;
                        float pos=225-float(last-first)*advance;
                        rect({cx-w*.5f-4,pos-3,w+8,float(last-first)*advance+6},
                             {7,10,26,uint8_t(separate?142:161)},4);
                        for(size_t j=first;j<last;j++){
                            auto& g=rows[j];
                            float x=std::max(0.f,g.x0-2),y=std::max(0.f,g.y0-1.5f);
                            Box s{x,y,std::min(320.f,g.x1+2)-x,std::min(240.f,g.y1+1.5f)-y};
                            item("ligne",s,{cx-s.w*k*.5f,pos+(advance-s.h*k)*.5f,s.w*k,s.h*k});
                            pos+=advance;
                        }
                    }
                    return;
                }
            }
            float x=320,y=240,x2=0,y2=0;
            for(const auto& a:b) if(writing(a)&&onscreen(a)){
                x=std::min(x,a.x0);y=std::min(y,a.y0);
                x2=std::max(x2,a.x1);y2=std::max(y2,a.y1);
            }
            x=std::max(0.f,x-2);y=std::max(0.f,y-2);
            x2=std::min(320.f,x2+2);y2=std::min(240.f,y2+2);
            if(x2>x&&y2>y){
                const float s=std::min(.89f,340.f/(x2-x));
                float w=(x2-x)*s,h=(y2-y)*s;
                Box dst{214-w*.5f,225-h,w,h};
                ramp({0,dst.y-16,428,h+31},{16,15,32,0},{7,11,24,142});
                rect(grow(dst,3.8f),{11,14,30,195},3.8f);
                item("sous-titres",{x,y,x2-x,y2-y},dst);
            }
        }
        return;
    }
    if(has(b,TITLE)){
        mode="titre";
        std::vector<Box> faces;
        for(auto& a:b)if(a.hash==TITLE && a.x1-a.x0>=172 && a.y1-a.y0>33 && a.y1-a.y0<78 && onscreen(a)){
            float y=std::max(0.f,a.y0-2);
            faces.push_back({std::max(0.f,a.x0-3),y,std::min(320.f,a.x1+3)-std::max(0.f,a.x0-3),std::min(240.f,a.y1+2)-y});
        }
        std::sort(faces.begin(),faces.end(),[](Box a,Box z){return a.y<z.y;});
        if(!faces.empty()){
            float step=std::min(158.f,402.f/float(faces.size()));
            float start=214-step*float(faces.size())*.5f;
            for(size_t i=0;i<faces.size();i++){
                Box s=faces[i];
                float w=step-4,h=w*s.h/s.w;
                item("titre",s,{start+step*float(i)+2,181-h*.5f,w,h});
            }
            return;
        }
    }
    if(has(b,DINNER)){
        mode="repas";
        ramp({0,190,428,50},{52,16,6,0},{29,9,23,99});
        // Keep the entire timing path and the live counters visible.
        item("Y",{15,47,110,90},{147,201,42,34.36f},true,13);
        item("B",{105,123,110,90},{193,201,42,34.36f},true,13);
        item("A",{195,47,110,90},{239,201,42,34.36f},true,13);
        // Certain visitors add a fourth key to the original touch sheet.
        // Leave the first three fixed so a click in flight stays on its key.
        const bool extra=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==DINNER && a.x0>=117 && a.x0<=124 && a.x1>194 && a.x1<204 &&
                   a.y0>7 && a.y0<17 && a.y1>75 && a.y1<84;
        });
        if(extra)item("X",{120,12,80,68},{286,202,38,32.3f},true,12);
        // Mouse and right stick can hit the moving prompts directly, including
        // the visitor on either side. Only attach keys to real game markers.
        for(const auto& a:t){
            if(a.hash==0x548ba0be357f0acdULL && a.x1-a.x0>350 && a.y0<12 && a.y1<80){
                target("bilan_repas",lower,{12,5,404,188},BTN_A);
                continue;
            }
            if(a.count!=6 || a.perspective || a.x1-a.x0<33 || a.x1-a.x0>35 ||
               a.y1-a.y0<33 || a.y1-a.y0>35 || a.y0<16 || a.y1>198)continue;
            const bool visitor=a.hash==0xc4e724e42bd68a99ULL;
            if(!visitor && a.hash!=0x548ba0be357f0acdULL)continue;
            float x=(a.x1+a.x0)*.5f,y=(a.y1+a.y0)*.5f;
            float left=std::max(0.f,x-35.f),topY=std::max(0.f,y-28.f);
            uint32_t button=visitor?BTN_X:x<157?BTN_Y:x>271?BTN_A:BTN_B;
            target(visitor?"invite_X":button==BTN_Y?"plat_Y":button==BTN_A?"plat_A":"plat_B",
                lower,{left,topY,std::min(428.f,x+35.f)-left,std::min(201.f,y+28.f)-topY},button);
        }
        return;
    }
    if(has(b,KEYS) && !has(b,NAME)){
        mode="surnom";
        // Keep the new friend at the original perspective and anchor the
        // full localized question under them. Preserve every keyboard row.
        ramp(whole,{48,58,125,255},{15,22,55,255});
        quad(top,{98,0,205,163},{0,0,200,159});
        ramp({0,140,200,100},{10,19,49,0},{9,12,38,241});
        quad(top,{0,165,428,75},{1,170,195,34.17f},false,5);
        rect({197,0,231,240},{22,32,68,227});
        ramp({198,0,230,240},{35,63,131,240},{34,24,83,242});
        Box kb{204,38,217,154.84f};
        panel(kb,5);
        // Keep all accents and the physical button positions. The three
        // lower actions are separate regions, wider than individual keys.
        item("nom",{6,21,308,27},{204,38,217,19.02f},false,3);
        item("touches",{6,48,308,161},{204,57.02f,217,113.43f},false);
        item("annuler",{6,209,106,31},{204,170.45f,74.68f,21.84f},false,2);
        item("aleatoire",{112,209,96,31},{278.68f,170.45f,67.64f,21.84f},false);
        item("valider",{208,209,106,31},{346.32f,170.45f,74.68f,21.84f},false,2);
        return;
    }
    if(has(b,NAME)){
        bool publicName=has(t,INFO);
        bool keyboard=has(b,KEYS);
        mode=keyboard?"clavier":publicName?"nom_public":"noms";
        if(publicName){
            // Keep the warning and both selectable identities visible together.
            rect({0,37,428,203},{255,245,226,255});
            ramp({0,37,428,203},{255,223,187,255},{255,251,233,255});
            Box warning{11,70,191,74.53f};
            panel(warning,4);
            quad(top,{0,37,428,167},warning,false,4);
            // The pennant is separate from the message. Keep the two
            // horizontal borders out of each other's sampling rectangles.
            quad(top,{115,204.25f,198,35.75f},{43,156,127,22.93f},false,5);
        }
        if(keyboard){
            Box kb{188,58,226,161.4f};
            panel(kb,5);
            item("clavier",{7,23,306,217},kb,false,5);
        }else{
            item("identites",{13,21,294,145},{208,61,214,105.5f});
            Box help{208,170,214,19};
            rect(help,{255,251,235,216},8);
            item("consigne",{14,182,292,22},{209,172,211,16});
            corners();
            if(!publicName){
                // The X legend belongs to an open-ended bottom sprite.
                // Complete its active or inactive rim like the side keys.
                key("accepter",{89,210,142,30},{93,211,138,38},{160,207,108,29.56f},BTN_X);
            }
        }
        return;
    }
    if(has(b,DIARY)){
        bool empty=t.size()<=3;
        mode="journal";
        if(empty){
            // Use the real open book as a writing surface, with a choice on each side.
            item("journal_titre",{0,0,110,23},{38,12,100,21});
            item("journal_1",{14,36,294,62},{66,57,296,62.4f});
            item("journal_2",{14,100,294,62},{66,123,296,62.4f});
            item("consigne",{0,181,320,24},{72,191,284,21.3f});
        } else {
            // Existing file details remain on the left. The two rows stay independently clickable.
            item("journal_titre",{0,0,110,23},{42,17,104,21.75f});
            item("journal_1",{14,36,294,62},{214,61,190,40.1f});
            item("journal_2",{14,100,294,62},{214,109,190,40.1f});
            item("consigne",{0,181,320,24},{212,158,194,14.55f});
        }
        corners();
        return;
    }
    // The full-size reel shares the watch search atlas. Keep the top
    // tension meter and warning unobscured, and map a circle to a circle.
    if(std::any_of(b.begin(),b.end(),[](const auto& a){
        return a.hash==0x9931d83305f9d30dULL && a.count==90 && a.x0>39 && a.x1<281 && a.y1>239;
    })){
        mode="peche";
        const Box reel{300,86,120,120};
        item("moulinet",{40,0,240,240},reel,true,60);
        return;
    }
    if(has(b,0x36ec73bb3b964113ULL)){
        if(has(t,INFO)||dialog){
            mode="decouverte";
            target("lire",lower,whole,BTN_A);
            return;
        }
        const bool beam=std::any_of(b.begin(),b.end(),[](auto& a){return
            a.hash==0x36ec73bb3b964113ULL && a.count==36 && a.x0>=217 && a.x1>318 && a.y0>204;});
        mode=beam?"tir":"loupe";
        // Use the watch's actual reticle (also during a discovery).
        // The beam tutorial and any screen without a reticle keep the
        // original free trackpad. Dedicated controls have hit priority.
        if(!beam)for(const auto& a:t){
            float w=a.x1-a.x0,h=a.y1-a.y0;
            if(!a.perspective && a.hash==0xa7c312601791f9b2ULL && a.count==42 &&
               w>=43 && w<=91 && std::fabs(w-h)<.6f){
                aimX=(a.x1+a.x0)*.5f;aimY=(a.y1+a.y0)*.5f;canAim=true;
            }
        }
        target("chercher",canAim?aiming:Box{2,2,316,185},whole);
        for(auto& a:t)if(a.hash==0x7bafa9816b26ae91ULL && a.x0<428 && a.x1>0){
            target("prendre",lower,{a.x0-9,a.y0-9,a.x1-a.x0+32,a.y1-a.y0+20},BTN_A);
        }
        key("retour",{0,206,64,34},{-8,207,72,38},{5,207,56,29.56f},BTN_B);
        // In the search-beam minigame the player has a stamina gauge here.
        // Never paint a generic stylus instruction over the remaining health.
        if(beam){
            key("tirer",{220,208,100,32},{220,207,112,38},{336,207,87,29.56f},BTN_A);
            return;
        }
        const bool bait=std::any_of(b.begin(),b.end(),[](const auto& a){
            return a.hash==0x36ec73bb3b964113ULL && a.count==36 && a.x0>89 && a.x1<235 && a.y0>206 && a.y0<219;
        });
        if(bait){
            // The top screen already has a localized bait button and the item count.
            // Reuse it as the touch target so both the count and the guide stay visible.
            target("appat",{93,212,138,28},{256,209,168,29},BTN_Y);
        }
        // Keep the original localized guide, separated from the space for dragging.
        Box d{bait?104.f:158.f,221,112,14};
        panel(d,6);
        item("indication",{89,192,142,18},d,false,6);
        return;
    }
    // Platform and carriage share a scrollable 440x180 route. Preserve the
    // full touch viewport, but never put the game's disabled map over a
    // conversation. Native confirmations keep the normal modal path.
    const auto railTab=std::find_if(b.begin(),b.end(),composition::railway::tab);
    if(!dimmed && !paused && !info && !has(b,WIN) && !has(b,LIST) &&
       std::any_of(b.begin(),b.end(),composition::railway::strip)){
        if(dialog){
            mode="lecture";
            target("lire",lower,whole,BTN_A);
            return;
        }
        mode="plan_train";
        // The arrival ticker ends at y=38 and the objective starts at y=211.
        // Leave the middle of the carriage and the right half unobstructed.
        const bool station=railTab!=b.end();
        const Box route{7,station?59.f:51.f,204,114.75f};
        constexpr Box paper{6,44,206,131};
        constexpr Box controls{6,176,206,33};
        if(!district || !fg){
            // Without the pre-shortcut copy, keep one intact LCD with a
            // single matching touch transform instead of drawing twice.
            Box lcd{6,45,216,162};
            panel(lcd,4);
            item("train",lower,lcd,false,4);

            return;
        }
        panel(paper,4);
        rect(paper,cream,4);
        rect(controls,{23,27,48,222},6);
        if(station){
            // Read the complete localized title, including long place names.
            quad(bottom,{0,0,320,20},{7,45,204,12.75f},false,3);
            item("carte_train",{296,28,24,32},{215,46,24,32},true,3);
        }
        constexpr Box viewport{0,26,320,180};
        quad(district,viewport,route,true,3);
        // The original Pad button starts at row 192. Keep its now visible
        // background out of the hit area without stretching the transform.
        target("ligne_train",{0,26,320,164},{route.x,route.y,route.w,route.h*164/180});
        struct Shortcut {const char* role; Box art,hit;};
        constexpr Shortcut keys[]={
            {"objectif",{6,210,42,48},{0,207,48,33}},
            {"mirapo",{48,204,54,54},{48,200,54,40}},
            {"velo",{104,204,54,54},{104,200,54,40}},
            {"radar",{159,204,55,54},{156,198,58,42}},
            {"recherche",{216,204,54,54},{214,198,56,42}},
            {"yo_kai_pad",{272,192,54,54},{270,190,50,50}}
        };
        for(int i=0;i<6;++i){
            const auto& shortcut=keys[i];
            if(!std::any_of(b.begin(),b.end(),[&](const auto& a){
                return (a.hash==MAP || a.hash==0x9d29518f002ec449ULL) &&
                       a.x0>=shortcut.art.x-2 && a.x0<shortcut.art.x+10 && a.y0>=shortcut.art.y-2;
            }))continue;
            const Box face{9.f+i*34,177.5f,30,30};
            quad(fg,shortcut.art,face,true,4);
            target(shortcut.role,shortcut.hit,grow(face,1),i==5?BTN_X:0);
        }
        return;
    }
    if(dialog && dimmed && !player){
        // A help page or a conversation is covering the input underneath it.
        mode="lecture";
        target("lire",lower,whole,BTN_A);
        return;
    }
    if(has(b,MAP) && has(b,MARK) && dimmed){
        mode="transition_carte";
        if(has(t,INFO)||dialog)target("avancer",lower,whole,BTN_A);
        return;
    }
    if(has(b,MAP) && has(b,MARK) && !dimmed){
        // Main gameplay. The map, tabs, heading and pad button are separate hit regions.
        mode="exploration";
        bool pad=false,worldMap=false,scale=false,radar=false,search=false,switchGoal=false;
        bool mirapo=false,bicycle=false;
        float heading=0;
        for(auto& a:b) {
            if(a.hash==MAP && a.x0>265 && a.y0>180 && onscreen(a))pad=true;
            // Match the live shortcut sprites, including the disabled state.
            if(a.hash==MAP && a.y0>=198 && a.y0<240 && a.x1-a.x0>=48 && a.x1-a.x0<=56){
                if(a.x0>=46 && a.x0<=50)mirapo=true;
                if(a.x0>=102 && a.x0<=106)bicycle=true;
            }
            if(a.hash==MAP && a.count==12 && a.x0<1 && a.x1>31 && a.x1<35 &&
               a.y0>26 && a.y0<30 && a.y1>58 && a.y1<62)switchGoal=true;
            if(a.hash==MAP && a.x0>210 && a.x0<233 && a.y0>183 && onscreen(a))search=true;
            if((a.hash==MAP || a.hash==0x9d29518f002ec449ULL) && a.x0>148 && a.x0<176 && a.y0>192 && onscreen(a))radar=true;
            if(a.hash==MAP && a.x0>290 && a.y0>=55 && a.y1>130)scale=true;
            if(a.hash==MAP && a.x0<3 && a.y0>200 && a.x1<80)worldMap=true;
            if(writing(a) && a.y0<=12 && a.y1<=20)heading=std::max(heading,a.x1-a.x0);
        }
        auto roads=[&](const char *role,Box src,Box dst,float radius){
            const auto &area=scene.district;
            if(!district || area.large!=worldMap){
                item(role,src,dst,false,radius);
                return;
            }
            src.x+=area.dx;src.y+=area.dy;
            src.w*=area.ratio;src.h*=area.ratio;
            quad(district,src,dst,true,radius);
            target(role,src,dst);
        };
        auto mapControls=[&](float x,float yy,float k){
            // Preserve a continuous hit surface for the slider thumb.
            auto tabButton=[&](const char* role,float sourceY,float height,float toY){
                Box source{295,sourceY,25,height};
                Box area{x,toY,36*k,height*k};
                if(fg){
                    // Reconstruct the round rim around the complete original
                    // state (three dots / crossed out and two Map colours).
                    // Never mirror a fragment of a word across an LCD edge.
                    const bool toggle=sourceY<100;
                    Box coin{x+2*k,toY+(toggle?-.7f:2.f)*k,31*k,31*k};
                    SDL_Color rim=toggle?SDL_Color{78,105,110,255}:
                        worldMap?SDL_Color{249,124,3,255}:SDL_Color{171,82,12,255};
                    SDL_Color paper=toggle?SDL_Color{231,247,236,255}:
                        worldMap?SDL_Color{255,212,69,255}:SDL_Color{254,250,201,255};
                    rect({coin.x+.5f*k,coin.y+1.5f*k,coin.w,coin.h},{11,20,43,82},15.5f*k);
                    rect(coin,rim,15.5f*k);
                    rect({coin.x+2.7f*k,coin.y+1.85f*k,25.6f*k,25.6f*k},paper,12.8f*k);
                    if(toggle){
                        quad(fg,{300.2f,34.4f,19.5f,14.4f},
                            {coin.x+4.0f*k,coin.y+7*k,22.9f*k,16.9f*k},true,3.8f*k);
                    }else{
                        quad(fg,{300.3f,154.6f,19.6f,23.2f},
                            {coin.x+4.75f*k,coin.y+1.9f*k,21.5f*k,25.45f*k},true,4.7f*k);
                    }
                    target(role,source,area);
                }else item(role,source,area);
            };
            tabButton("bulle",27,33,yy);
            // The original contains one 8 px rail and two 18 px thumbs.
            // Isolate them from the other cells. There is deliberately no
            // opaque touch rectangle behind the floating slider.
            Box track{x+5.5f*k,yy+33*k,25*k,89*k};
            const float cx=track.x+13*k;
            const auto thumb=std::find_if(b.begin(),b.end(),[](const auto& a){
                return a.hash==MAP && a.count==18 && a.x0>298 && a.x0<300 &&
                       a.x1>316 && a.x1<318 && a.y0>63 && a.y1<141 &&
                       a.y1-a.y0>17 && a.y1-a.y0<19;
            });
            if(fg && thumb!=b.end()){
                const float y0=track.y;
                // The two round cuts retain the original + and - symbols.
                // Keep the grab area full width, including the space along
                // the rail, and the same linear travel as the native input.
                rect({cx-3.1f*k,y0+5*k,6.2f*k,76*k},{21,30,51,223},3.1f*k);
                rect({cx-1.6f*k,y0+5*k,3.2f*k,76*k},{255,250,231,251},1.6f*k);
                auto endCap=[&](float v,float cy,float h){
                    const float ty=y0+cy*k;
                    rect({cx-6.72f*k,ty-6.72f*k,13.44f*k,13.44f*k},{40,37,52,244},6.72f*k);
                    rect({cx-5.62f*k,ty-5.62f*k,11.24f*k,11.24f*k},{255,252,239,255},5.62f*k);
                    quad(fg,{304.1f,v,7.8f,h},{cx-4.1f*k,ty-h*.525f*k,8.2f*k,h*1.05f*k},true);
                };
                endCap(60.05f,5.95f,7.9f);
                endCap(142.05f,82.05f,3.9f);
                const float value=std::clamp(((thumb->y0+thumb->y1)*.5f-77.f)/50.f,0.f,1.f);
                const float mid=y0+(22.6f+42.4f*value)*k;
                rect({cx-9.85f*k,mid-9.85f*k,19.7f*k,19.7f*k},{252,249,230,253},9.85f*k);
                quad(fg,{thumb->x0,thumb->y0,18,18},{cx-9*k,mid-9*k,18*k,18*k},true,9*k);
                target("zoom",{295,60,25,89},track);
            }else{
                // Preserve functionality if the transparent replay is absent.
                item("zoom",{295,60,25,89},track,true,7*k);
            }
            tabButton("carte",150,36,yy+123*k);
        };
        if(worldMap){
            mode="carte";
            // The city name, actual district, scale and four pan arrows stay
            // together on the left. The chosen area stays visible on the right.
            if(has(t,0xd82c8ec7069701d9ULL) || has(t,0xa743b35789249648ULL)){
                ramp({0,38,187,173},{100,187,221,0},{44,91,157,172});
                rect({186.5f,0,1.5f,211},{27,48,88,236});
                rect({185.2f,0,1.3f,211},{255,236,151,248});
            }
            Box block{6,51,151,128};
            panel(block,7);
            rect(block,{248,247,236,255},7);
            item("lieu",{33,0,254,21},{10,54,143,11.83f});
            roads("quartier",{19,22,280,187},{6,71,151,100.85f},4);
            if(scale)mapControls(159,58,.704f);
            if(fg) {
                Box back{5,181,45.5f,29.52f};
                quad(fg,{-8,208,74,48},back,true);
                target("retour",{0,208,64,32},back,BTN_B);
                // Keep the active arrows clear of place names. A blank
                // position is shown as a subtle dot at the limit of travel.
                bool live[4]{};
                for(auto& a:b){
                    const auto p=composition::map_pan(a);
                    if(p.slot<0 || live[p.slot])continue;
                    live[p.slot]=true;
                    Box hit{a.x0,a.y0,a.x1-a.x0,a.y1-a.y0};
                    Box dst{58.f+26.f*p.slot,184.15f,21,21};
                    rect({dst.x,dst.y+.9f,dst.w,dst.h},{17,22,55,74},10.5f);
                    rect(dst,{246,243,216,255},10.5f);
                    rect(grow(dst,-1.2f),{32,66,117,255},9.3f);
                    // Rebuild these small directional chevrons at output
                    // resolution. Keep the original pulse above a legible floor.
                    const float cx=dst.x+10.5f,cy=dst.y+10.5f;
                    const float tx=p.slot==0?-1.f:p.slot==3?1.f:0.f;
                    const float ty=p.slot==1?-1.f:p.slot==2?1.f:0.f;
                    const float ax=cx+tx*2.f,ay=cy+ty*2.f;
                    const float ink=.89f+std::clamp(a.alpha,0.f,.5f)*.22f;
                    constexpr float radius=1.27f;
                    auto cap=[&](float x,float y){
                        rect({x-radius,y-radius,radius*2,radius*2},{255,253,231,255},radius);
                    };
                    cap(ax,ay);
                    for(float sign:{-1.f,1.f}){
                        float bx=cx-1.6f*tx+sign*4.85f*ty;
                        float by=cy-1.6f*ty-sign*4.85f*tx;
                        float nx=(ay-by)/6.04f,ny=(bx-ax)/6.04f;
                        SDL_Vertex v[8]{};
                        for(int i=0;i<4;i++){
                            float width=i==0?-1.52f:i==1?-radius:i==2?radius:1.52f;
                            SDL_FColor shade{ink,.99f*ink,.91f*ink,(i==0||i==3)?0.f:1.f};
                            v[i*2]={{ax+width*nx,ay+width*ny},shade,{}};
                            v[i*2+1]={{bx+width*nx,by+width*ny},shade,{}};
                        }
                        int indices[18]{0,1,2,2,1,3,2,3,4,4,3,5,4,5,6,6,5,7};
                        SDL_RenderGeometry(r,nullptr,v,8,indices,18);
                        cap(bx,by);
                    }
                    target("defiler",hit,dst);
                }
                for(int i=0;i<4;i++)if(!live[i])rect({67.f+26.f*i,193,3,3},{255,251,226,137},1.5f);
            }else item("retour",{0,208,64,32},{7,184,52,26},false,0,BTN_B);
            return;
        }
        if(dialog && std::any_of(t.begin(),t.end(),[](auto& a){return a.hash==INFO &&
                a.x1-a.x0>375 && a.y0>21 && a.y0<105 && a.y1-a.y0<=115;})){
            // The game has disabled the Pad and map controllers for this central
            // tutorial card. Retain the objective pin plus a larger map beneath it.
            mode="guide_carte";
            ramp({0,120,428,120},{11,23,48,0},{11,23,48,125});
            // Use the very same pre-frame snapshot and aperture used
            // when placing the names. The old, wider crop also exposed
            // the top edge of the Pad and two partially printed labels.
            Box d{151,130,126,104};
            panel(d,6);
            rect(d,{255,244,209,255},6);
            roads("quartier",{49,38,222,159},{151,142,126,90.2432f},5);
            item("lieu",{33,0,254,21},{152,130.75f,124,10.252f});
            target("lire",lower,whole,BTN_A);
            return;
        }
        // During a conversation the dialogue has exclusive input. A distant
        // character, marker or transient banner must never move a control.
        if(dialog){
            target("lire",lower,{0,150,428,90},BTN_A);
            return;
        }
        // Fixed 16:9 safe area. Room below the map for the objective ribbon.
        // Leave the source crop live: only the frame is anchored, the streets,
        // heading, party markers and zoom level still come from the game.
        // The player name and health strip sit higher than a normal quest
        // ribbon. Move the entire map and all hit regions together.
        const bool night=std::any_of(t.begin(),t.end(),[](const auto& a){
            return a.zombieDial || composition::zombie::objective(a.hash);
        });
        constexpr float left=8.f,side=106.f*.80f;
        const float floor=night?186.f:203.f;
        constexpr float paper=side*159.f/222.f,header=11.15f;
        const float y=floor-paper-header,centre=left+side*.5f;
        const Box d{left,y,side,header+paper};
        panel(d,5.1f);
        rect(d,{255,239,188,253},5.1f);
        roads("plan",{49,38,222,159},{left,floor-paper,side,paper},4.18f);
        rect({left,y,side,header+.6f},{254,250,242,255},4.1f);
        // Fit the text itself rather than shrinking it with the outer panel.
        // Long district headings cannot intersect the two camera controls.
        const float factor=std::min(.424f,56.f/std::max(112.f,heading));
        const float hw=std::min(29.35f,127*factor);
        item("lieu",{161.f-hw/factor,0,2*hw/factor,21},
             {centre-hw,y+header*.5f-factor*10.5f,hw*2,21*factor});
        if(scale)mapControls(94.7f,night?115.2f:132.2f,.44f);
        if(!dialog && railTab!=b.end())
            item("plan_train",{296,28,24,32},{96,162,24,32},true,3);
        if(switchGoal) {
            // Use the entire 28 x 28 localized story / quest / back state.
            // Reserve a small gutter between the switch and the map tool rail.
            constexpr float edge=113.35f,sz=24.f;
            const Box dst{edge,y+.36f,sz,sz};
            rect({edge+.22f,dst.y+.95f,sz,sz},{23,35,60,108},5.65f);
            rect(dst,{43,43,59,248},5.65f);
            rect(grow(dst,-.55f),{255,249,235,255},5.12f);
            quad(fg?fg:bottom,{.03f,28.03f,27.94f,27.94f},
                 grow(dst,-1.25f),fg!=nullptr,3.36f);
            target("objectif",{0,28,33,32},dst);
        }
        for(int i=0;i<2;++i){
            const Box label{left+(i?side-12.4f:1.04f),y+1.15f,11.36f,8.34f};
            rect({label.x,label.y+.5f,label.w,label.h},{58,49,81,91},3.92f);
            quad(fg?fg:bottom,{i?290.2f:.28f,fg?-1.8f:.22f,29.52f,fg?21.55f:19.52f},label,fg!=nullptr,3.98f);
            target(i?"camera_droite":"camera_gauche",{i?287.f:0.f,0,33,24},grow(label,.85f),i?BTN_R:BTN_L);
        }
        // Two fixed rows below the clock. Each face has its own hit box;
        // hidden actions leave their slot free instead of shifting the others.
        auto shortcut=[&](const char* role,Box hit,Box art,float cx,float cy,uint32_t key=0){
            constexpr float size=36.55f;
            Box face{cx-size*.5f,cy-size*.5f,size,size};
            if(fg)quad(fg,art,face,true);
            else quad(bottom,hit,face,false,9.f);
            target(role,hit,{cx-19.5f,cy-19.5f,39,39},key);
        };
        if(radar)shortcut("radar",{156,198,58,42},{159.5f,203,55.25f,56},322,79);
        if(search)shortcut("recherche",{214,198,56,42},{215.4f,203,55.2f,56},362,79);
        if(pad)shortcut("yo_kai_pad",{270,190,50,50},{271,191,55.5f,55.5f},402,79,BTN_X);
        if(mirapo)shortcut("mirapo",{48,200,54,40},{47.5f,203,55.25f,56},342,119);
        if(bicycle)shortcut("velo",{104,200,54,40},{103.5f,203,55.25f,56},382,119);
        return;
    }
    if(has(b,PAD) && !dimmed){
        mode="applications";
        item("yo_kai_pad",{0,0,132,22},{6,2,132,22});
        item("portefeuille",{214,0,106,19},{322,3,106,19});
        // Group the page shortcuts with the active page, clear of the
        // diagonal banner and just above the first row of application art.
        rect({150,23.5f,128,18.75f},{39,29,79,134},9.375f);
        item("pages",{121,24,80,16},{173,24.78f,82,16.4f});
        item("page_precedente",{0,24,18,16},{154.5f,24.9f,18,16},true,0,BTN_L);
        item("page_suivante",{302,24,18,16},{255.5f,24.9f,18,16},true,0,BTN_R);
        // Keep drag coordinates continuous across the unused spaces between apps.
        for(int j=0;j<2;j++) {
            float x=j==0?12.f:20.f,srcY=j==0?40.f:110.f,y=j==0?41.f:112.f;
            target("glisser",{x,srcY,288,70},{34,y,360,70});
            for(int i=0;i<4;i++){
                const float left=(i==0&&j==0)?4.f:0.f;
                const float right=(i==3&&j==1)?4.f:0.f;
                Box s{x+i*72.f+left,srcY,72-left-right,70};
                item("application",s,{43.f+90*i+left,y,s.w,70});
            }
        }
        item("precedente",{0,85,16,46},{5,85,19,54.625f},true,0,BTN_L);
        item("suivante",{304,85,16,46},{404,85,19,54.625f},true,0,BTN_R);
        rect({72,183,284,22},{252,254,255,218},11);
        item("aide",{0,181,320,24},{76,184,276,20.7f});
        corners(true);
        return;
    }
    if(has(b,0xb208bc1e66d3a347ULL) && has(b,LIST) && !dimmed) {
        // The shop uses the same item-card vertices as the bag. They are
        // already on the left. Keep the live prices and money to the right.
        bool quantity=std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==LIST && a.x0<=1 && a.x1>=319 && a.y0<=1 && a.y1>=239;
        });
        mode=quantity?"quantite":"boutique";
        if(quantity){
            Box field{234,36,172,164};
            panel(field,6);
            item("quantite",{76,40,168,160},field,false,6);
        }else{
            constexpr float k=.682f,x=202.f,y=41.f;
            rect({x-1.25f,y-1.25f,320*k+2.5f,180*k+2.5f},{18,31,42,101},6.25f);
            rect({x,y,320*k,180*k},{255,253,230,187},5);
            item("rayon",{0,20,320,38},{x,y,320*k,38*k},true,3);
            item("prix",{0,58,320,142},{x,y+38*k,320*k,142*k});
        }
        // The currency has a short dark bar that should meet the right edge.
        if(!quantity){
            item("commerce",{0,0,112,23},{196,1,101,20.74f});
            item("argent",{216,0,104,19},{328,1,100,18.27f});
        }
        corners();
        return;
    }
    // The Mt. Wildwood Crank-a-kai and the Dream Wheel use different
    // wallpapers. Identify the shared localized controls, not the skin.
    // A save/confirmation dialog must still take precedence over them.
    constexpr uint64_t wheel=0x907f20dd84c41a3bULL;
    if(has(b,wheel) && !dimmed){
        const bool rolling=std::any_of(b.begin(),b.end(),[](const auto& a){
            return !a.hash && a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239 &&
                   a.alpha>.14f && a.alpha<.51f;
        });
        if(rolling){
            // During the spin the game disables the entire lower UI.
            // Keep the live animation and its prize at full size.
            // Wildwood announces prizes in a speech bubble, whereas
            // the Dream Wheel uses an information panel.
            const bool award=dialog && has_text(t);
            mode=award?"lot":"roue";
            if(award)target("recevoir",lower,{0,150,428,90},BTN_A);
            return;
        }
        const bool coins=has(b,LIST);
        mode=coins?"pieces":"tirage";
        ramp(whole,{71,60,162,255},{96,183,248,255});
        ramp({0,91,428,149},{227,241,255,0},{235,250,253,237});
        ramp({0,0,428,32},{38,29,81,255},{19,39,94,255});
        rect({0,31.25f,428,1.25f},{255,210,84,255});
        item("titre",{0,0,105,22},{9,4,110.25f,23.1f});
        item("tickets",{118,0,84,23},{329,3,90.72f,24.84f});
        // Preserve the full price ribbons, coin description, prizes and
        // all four corners of the prize wheel at their original aspect.
        const Box poster=coins?Box{9,51,224.7f,126}:Box{9,48,235.4f,132};
        panel(poster,4);
        quad(top,whole,poster,false,4);
        if(coins){
            constexpr float k=.55f;
            Box rack{243,114-92*k,320*k,184*k};
            panel(rack,5);
            rect(rack,{36,53,102,255},5);
            rect({rack.x,rack.y,rack.w,36*k},{65,103,159,255},5);
            rect({rack.x,rack.y+5,rack.w,36*k-5},{65,103,159,255});
            // Keep the focus ring and page arrows on a single continuous
            // surface. Split the hit regions only, between tab and grid.
            quad(fg?fg:bottom,{0,23,320,184},rack,fg!=nullptr,5);
            target("famille",{0,23,320,33},{rack.x,rack.y,rack.w,33*k});
            target("pieces",{0,56,320,151},{rack.x,rack.y+33*k,rack.w,151*k});
        }else{
            // The ring, its instruction and this one button have
            // different extents. Only the button launches a spin.
            rect({252,85,169,62},{40,40,101,124},8);
            rect({252,83,169,62},{253,251,238,254},8);
            item("tourner",{14,83,292,60},{254.2f,88,164.6f,33.82f});
            // Include the complete localized line, even when it extends
            // beyond the English text. Keep short translations at full size.
            float half=118.f;
            for(const auto& a:b)
                if(writing(a) && a.y0>=178 && a.y1<=208)
                    half=std::min(160.f,std::max({half,162.f-a.x0,a.x1-158.f}));
            const float scale=159.f/(2*half);
            item("consigne",{160-half,180,2*half,26},{257,132-13*scale,159,26*scale});
        }
        corners(coins);
        return;
    }
    // The title atlas is mapped from each cartridge by language_roles.h.
    // These apps all retain both LCDs while browsing, even if the selection
    // has no description text. Keep the two views in disjoint rectangles.
    const bool mirror=has(b,0x1434cbfc29d44e4cULL);
    const bool forecast=has(b,0x5250dacafae1f824ULL);
    const bool treasure=has(b,0xd9c428190841ad8cULL);
    const bool spots=has(b,0xe2569aa07e530da4ULL);
    const bool quests=has(b,0x20b727ba8e026e28ULL);
    // mm_cmn_ds00 changes with the Pad theme. The native ribbon spans the
    // same row for every skin. Only use it together with a known app atlas.
    const bool padRibbon=padMotion || (padSkin && has(b,0x5e7cb0e76156b62fULL) && has(b,CHOICE)) ||
        std::any_of(b.begin(),b.end(),[](const auto& a){
        return a.hash==0x985b090c2f3d5cfdULL ||
            (a.width==64 && a.height==128 && a.format==13 && a.x0<=1 && a.x1>=319 &&
             a.y0>=-1 && a.y0<=1 && a.y1>=22 && a.y1<=25);
    });
    // Wanted uses a language-independent poster grid, even with no arrests.
    const bool wanted=has(b,0x8832ef1612d81fa2ULL);
    // mm_oshirasetter_d00 title sheets in FR, EN, DE, IT and ES.
    // Require a live list control or the ribbon as well as the app title.
    const bool kaiNet=(has(b,0x481885c8b110fa72ULL) || has(b,0xe510149ec8319951ULL) ||
        has(b,0xc2e813a7e4e302dfULL) || has(b,0x577869f6509136ccULL) ||
        has(b,0xb8e1a48ea831cb73ULL)) &&
        (padRibbon || has(b,0x38c640b909955855ULL) || has(b,0x0f375d75c302b02dULL));
    if(!dimmed && (kaiNet || (padRibbon &&
       (mirror || forecast || treasure || spots || quests || wanted)))){
        mode=kaiNet?"kainet":mirror?"telemiroir":forecast?"meteo":treasure?"tresors":spots?"spots":wanted?"wanted":"quetes";
        const bool gallery=spots||quests;
        const bool tabs=gallery||mirror;
        const bool list=treasure&&has(b,LIST);
        const SDL_Color sky=forecast?SDL_Color{57,147,211,255}:
            treasure?SDL_Color{37,146,153,255}:SDL_Color{73,100,172,255};
        const SDL_Color horizon=mirror?SDL_Color{50,159,165,255}:
            forecast?SDL_Color{127,211,208,255}:SDL_Color{103,75,157,255};
        ramp(whole,sky,horizon);
        // Faint halftone along the margins, away from text and thumbnails.
        std::vector<SDL_Vertex> dots;
        dots.reserve(1800);
        for(int j=0;j<5;j++)for(int i=0;i<32;i++){
            const float xx=i*14.f+(j%2)*7.f,sz=3.f-j*.56f;
            for(float yy:{24.f+j*7,203.f-j*7}){
                const SDL_FColor shade{.9f,1.f,1.f,.115f};
                SDL_Vertex n{{xx,yy-sz},shade,{}},e{{xx+sz,yy},shade,{}};
                SDL_Vertex w{{xx-sz,yy},shade,{}},s{{xx,yy+sz},shade,{}};
                dots.insert(dots.end(),{n,e,w,w,e,s});
            }
        }
        SDL_RenderGeometry(r,nullptr,dots.data(),int(dots.size()),nullptr,0);

        // Stretch only the empty span of the ribbon. Keep translated titles,
        // discovery percentages and counters at the game's native aspect.
        auto art=[&](Box src,Box dst){quad(fg?fg:bottom,src,dst,fg!=nullptr);};
        const float split=kaiNet?122.f:wanted?202.f:166.f;
        art({0,0,split,23},{0,0,split,23});
        art({split,0,12,23},{split,0,120,23});
        art({split+12,0,308-split,23},{split+120,0,308-split,23});

        constexpr Box detail{7,55,214,120};
        panel(detail,5);
        quad(top,whole,detail,false,5);
        constexpr float scale=.6f, left=229.f, mid=115.f;
        constexpr float start=mid-91.f*scale;
        constexpr Box tray{left,start,320*scale,182*scale};
        panel(tray,5);
        rect(tray,forecast?SDL_Color{130,200,224,255}:SDL_Color{84,148,185,255},5);
        auto slot=[&](float x,float y,float w,float h)->Box{
            return {left+x*scale,start+(y-24.f)*scale,w*scale,h*scale};
        };
        if(gallery && fg){
            // Only five complete cards fit between the navigation arrows.
            // Keep the original hit coordinates, including horizontal drags.
            art({0,24,320,35},slot(0,24,320,35));
            rect(slot(0,59,320,139),{33,53,107,230},3);
            art({23,59,274,139},slot(23,59,274,139));
            art({5,199,310,6},slot(5,199,310,6));
            target("galerie",{0,24,320,182},tray);
            for(const auto& a:b){
                if(a.hash!=CHOICE || a.y0<100 || a.y1>152 ||
                   a.y1-a.y0<35 || a.x1-a.x0>19 || !onscreen(a))continue;
                const bool prev=a.x0<16;
                if(!prev && a.x0<300)continue;
                const float cx=left+(prev?7.f:185.f);
                // The native arrow is baked over the next column. Draw the
                // chevron in the margin without sampling that column.
                for(float sign:{-1.f,1.f}){
                    const float ax=cx+(prev?-2.f:2.f),bx=2.f*cx-ax;
                    const float ay=mid+5.f,by=ay+sign*7.5f;
                    const SDL_FColor ink{1.f,1.f,.95f,1.f};
                    SDL_Vertex v[4]={{{ax-1.2f,ay},ink,{}},{{ax+1.2f,ay},ink,{}},
                                     {{bx-1.2f,by},ink,{}},{{bx+1.2f,by},ink,{}}};
                    const int idx[]={0,1,2,2,1,3};
                    SDL_RenderGeometry(r,nullptr,v,4,idx,6);
                }
                target(prev?"precedente":"suivante",{prev?0.f:304.f,105,16,42},
                       {cx-7,mid-10,14,30});
            }
        }else if(treasure && fg){
            // The contextual help strip is a separate draw below the list.
            // Give the localized line a wider, opaque base of its own.
            item(list?"liste_tresors":"choix_tresors",{0,24,320,154},slot(0,38,320,154),true,4);
            rect({69,179,290,21},{255,253,242,242},10.5f);
            art({0,180,320,26},{84,179,260,21.125f});
        }else{
            // Preserve the scrolling mask, the weather presenter and the
            // original destination art without the 3DS action row.
            item(kaiNet?"publications":mirror?"destinations":forecast?"previsions":"liste",{0,24,320,182},tray,false,5);
        }
        if(tabs){
            target("gauche",{0,25,20,30},slot(0,24,20,33),BTN_L);
            target("droite",{300,25,20,30},slot(300,24,20,33),BTN_R);
        }
        const bool accept=has(b,0x0f375d75c302b02dULL);
        key("retour",{0,208,64,32},{-8,207,72,38},{5,207,56,29.56f},BTN_B);
        if(accept)key("choisir",{260,208,60,32},{260,207,72,38},{367,207,56,29.56f},BTN_A);
        const bool y=has(b,0x9b914890bc6e6271ULL);
        if(y)key(kaiNet?"annuler":"magazine",{64,209,98,31},{64,211,98,38},{132,207,77,29.86f},BTN_Y);
        if(has(b,0xa9ccb31d8790d3ebULL))
            key("changer",{162,209,98,31},{162,211,98,38},{y?219.f:345.f,207,77,29.86f},BTN_X);
        return;
    }
    // The bag uses its own ribbon, not the generic MENU sheet. Match its
    // row of tabs even while the title slides offscreen during transitions.
    const bool bagTabs=std::any_of(b.begin(),b.end(),composition::inventory_tabs);
    if(bagTabs && !dimmed && (profile || has(t,0x5af848e636e74281ULL))){
        // The large illustration, item effects and localized strings are
        // live upper-screen draws, already laid out at the left by the GPU.
        const bool recipient=has(b,0x3c24a5654947aa87ULL) && has(b,INFO);
        mode=recipient?"inventaire_cible":"inventaire";
        constexpr float k=.675f;
        constexpr Box tray{205,55,320*k,183*k};
        if(profile){
            // Equipment replaces the item card with a full-width stat
            // comparison. Fit that complete view beside the party picker.
            mode="inventaire_equipement";
            ramp(whole,{38,108,124,255},{75,54,123,255});
            constexpr Box stats{6,55,214,120},party{226,51,196,127.77f};
            panel(stats,5);
            quad(top,whole,stats,false,5);
            panel(party,5);
            item("equiper",{0,0,316,206},party,false,5);
        }else if(recipient || !fg){
            // Preserve the actual target list, HP gauges and scrolling mask.
            constexpr Box list{205,47,320*k,206*k};
            panel(list,5);
            item(recipient?"destinataire":"objets",{0,0,320,206},list,false,5);
        }else{
            // A single ribbon across the canvas. The original category is
            // on its left, the localized bag name and sort mode on its right.
            rect({159,2,110,22},{255,251,238,245},11);
            quad(fg,{0,0,108,22.5f},{170,2.9f,98,20.42f},true);
            rect({330,1,92,22},{44,33,32,255},10);
            quad(fg,{114,0,92,23},{333,1,86,21.5f},true,8);
            if(has(b,0x9b914890bc6e6271ULL))
                target("tri",{114,0,92,22},{330,1,92,22},BTN_Y);

            // Keep the entire surface continuous for dragging. Only the
            // shoulder legends and sort indicator act like physical keys.
            rect({204,56,219,126},{22,14,59,80},8);
            rect(grow(tray,1.3f),{38,27,64,224},7.3f);
            rect(grow(tray,.65f),{255,249,226,223},6.65f);
            rect(tray,{40,72,126,255},6);
            rect({205,55,216,24},{118,163,205,255},6);
            rect({205,72,216,7},{118,163,205,255});
            item("objets",{0,23,320,183},tray,true,6);
            target("gauche",{0,24,16,30},{tray.x,tray.y,16*k,31*k},BTN_L);
            target("droite",{304,24,16,30},{tray.x+304*k,tray.y,16*k,31*k},BTN_R);
        }
        corners(true);
        return;
    }
    if((has(b,MENU) || (padSkin && padRibbon)) && !dimmed){
        const bool guide=has(b,0xf179cf40c99e040bULL),missions=has(b,0x20b727ba8e026e28ULL);
        const bool prefs=has(b,0x3b27fda97ebbae14ULL);
        const bool trophies=has(b,0x7fdc6d0c5faa2aa9ULL) && has(t,0xf64ed659b5baaf2bULL);
        mode=guide?"aide":missions?"quetes":prefs?"reglages":trophies?"trophees":"menu";
        // Apps without fixed tabs must keep the original touch surface
        // intact. Reuse the two panels used by the Pad's network screens.
        if(!guide && !missions && !prefs && !trophies && padSkin && !isMovie &&
           !expanded && has(b,CHOICE) && !has(b,PAD)){
            padPanels("application");
            return;
        }
        auto hint=[&](float y){
            rect({69,y,290,21},{253,254,255,215},10.5f);
            item("description",{0,182,320,22},{74,y+1,280,19.25f});
        };
        if(trophies && !has(b,LIST)){
            item("liste_trophees",{14,75,292,52},{116,165,196,34.9f});
            hint(202);
            corners();
            return;
        }
        if(guide || prefs){
            ramp({0,0,428,27},{29,27,73,253},{16,42,94,251});
            // These captions and tabs can be absent from the foreground
            // replay. Preserve the native composited strip and its tab labels.
            item("titre",{0,0,116,23},{0,0,116,23},false);
            quad(bottom,{116,0,12,23},{116,0,120,23});
            quad(bottom,{128,0,192,23},{236,0,192,23});
            if(prefs){
                Box d{148,37,273,130};
                rect(grow(d,2),{245,249,255,183},7);
                item("parametres",{0,27,320,152},d);
                hint(179);
            } else {
                Box d{160,37,261,142.73f};
                rect(grow(d,2),{245,249,255,164},7);
                item("categories",{0,23,320,35},{160,37,261,28.55f},false);
                item("guides",{0,58,320,142},{160,65.55f,261,115.82f},false);
            }
            corners(prefs);
            return;
        }
        // A selected quest, item or list illustration belongs next to the active entries.
        // This menu shares its header, tabs and action row, and keeps each row interactive.
        ramp(whole,{124,83,195,255},{125,205,252,255});
        ramp({0,128,428,112},{232,243,255,0},{239,250,247,241});
        Box d{6,56,196,109.91f};
        panel(d,5);quad(top,whole,d,false,5);
        ramp({0,0,428,28},{32,27,73,253},{18,35,86,255});
        item("titre",{0,0,114,23},{7,2,114,23});
        item("tri",{114,0,206,23},{196,1,206,23});
        const float k=.662f,w=320*k,x=421-w,y=51;
        rect({x,y,w,183*k},{245,249,255,133},6);
        item("categories",{0,23,320,35},{x,y,w,35*k});
        item("liste",{0,58,320,149},{x,y+35*k,w,149*k});
        corners(true);
        return;
    }
    if(player && b.size()<6){
        mode="dialogue";
        if(dialog)target("lire",{0,0,280,183},{0,145,428,95},BTN_A);
        item("defilement",{266,201,50,39},{387,6,34,26.52f});
        return;
    }
    if(dialog && !info && b.size()<3)target("lire",{0,0,264,180},{0,155,400,85},BTN_A);
    if(b.size()<=2&&!has_text(b)){
        for(const auto& a:b) if(a.hash && a.x1-a.x0<210 && a.y1-a.y0<130 && onscreen(a)){
            Box s{std::max(0.f,a.x0),std::max(0.f,a.y0),std::min(320.f,a.x1)-std::max(0.f,a.x0),std::min(240.f,a.y1)-std::max(0.f,a.y0)};
            item("action",s,{421-s.w*.8f,6,s.w*.8f,s.h*.8f});
        }
        return;
    }
    if(padMotion)return; // never put a partial touch screen over the upper one
    // Layouts without a dedicated rule. Group intersecting layers so the parts
    // of each control travel together. Uniform scale and monotone extra spacing
    // preserve a separating axis between each pair, without duplicating the LCD.
    bool world=std::count_if(t.begin(),t.end(),[](const auto& a){return a.perspective;})>3;
    std::vector<Box> blocks;
    for(const auto& a:b){
        if(fullTint(a)){blocks.clear();continue;}
        if(!composition::keep(a)||!onscreen(a)||a.x1<=a.x0||a.y1<=a.y0)continue;
        float x=std::max(0.f,a.x0-1),y=std::max(0.f,a.y0-1);
        Box s{x,y,std::min(320.f,a.x1+1)-x,std::min(240.f,a.y1+1)-y};
        if(s.w<2.1f || s.h<2.1f || (s.w>315 && s.h>214))continue;
        for(size_t n=0;n<blocks.size();){
            auto& o=blocks[n];
            if(o.x>s.x+s.w+1 || s.x>o.x+o.w+1 || o.y>s.y+s.h+1 || s.y>o.y+o.h+1){++n;continue;}
            float right=std::max(o.x+o.w,s.x+s.w),bottomY=std::max(o.y+o.h,s.y+s.h);
            s.x=std::min(s.x,o.x);s.y=std::min(s.y,o.y);s.w=right-s.x;s.h=bottomY-s.y;
            o=blocks.back();blocks.pop_back();n=0;
        }
        blocks.push_back(s);
    }
    if(dialog)target("avancer",lower,whole,BTN_A);
    if(blocks.empty()||!fg){
        // Empty fades should not leave a miniature in front of the 3D camera.
        mode=dialog?"dialogue":"transition";
        if(!dimmed && !dialog)target("surface",lower,whole);
        return;
    }
    mode="adaptation";
    bool large=std::any_of(blocks.begin(),blocks.end(),[](const Box& s){return s.w>205 && s.h>97;});
    // An unclassified full menu can contain its own translucent text,
    // lists and banners. An opaque card keeps the two sets of text apart.
    // Small independent elements are still moved as individual controls.
    if(!world && !dialog && large && has_text(b)){
        curtain(.56f);
        Box menu{68,12,292,219};
        panel(menu,5);
        item("menu_complet",lower,menu,false,5);
        return;
    }
    if(large || (!world && has_text(b)))curtain(large?.42f:.23f);
    const float h=dialog?140.f:226.f;
    float k=dialog?.565f:world?.79f:.92f;
    if(large&&!dialog)k=.9f;
    auto edge=[](float v){return std::clamp((v-.23f)/.54f,0.f,1.f);};
    for(auto& s:blocks){
        float x=6+k*s.x+(416-320*k)*edge((s.x+.5f*s.w)/320);
        float y=6+k*s.y+(h-240*k)*edge((s.y+.5f*s.h)/240);
        Box d{x,y,s.w*k,s.h*k};
        if(has_text(b)&&s.h<34 && s.w>70)rect(grow(d,1.3f),{16,27,64,174},3.5f);
        item("element",s,d);
    }
}
} // namespace frontend
