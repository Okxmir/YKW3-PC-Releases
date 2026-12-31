// English Medallium. These two X legends are single baked sprites, not
// separate runs of text and icons. Reflow just their 4x HD cells at upload.
// Keep the original letterforms, use the actual medal texture and restore
// the small edge of the face that used to sit under the last letter.
// Pixels outside the two cells, the source pack and user PNGs stay intact.
namespace viewer_art {
using Bytes=std::vector<uint8_t>;
struct Pixel {uint8_t r,g,b,a;};
// Width is the full 62-texel cell. Its last two texels contain
// the cropped edge of the old head even though the medal is narrower.
constexpr int left=832,top=480,width=248,height=104;
constexpr uint64_t page=0x9f2840c242dda948ULL;
struct Sheet {
    Bytes rgba;
    void put(int x,int y,Pixel p){
        auto pos=size_t((x-left)*(height*2)+y-top)*4;
        std::memcpy(&rgba[pos],&p,4);
    }
    static Pixel pixel(const Bytes& data,int pitch,int x,int y) {
        Pixel p;
        std::memcpy(&p,&data[4*size_t(x*pitch+y)],4);
        return p;
    }
    static float ink(const Bytes& data,int x,int y,bool face){
        // Exclude the gold rim above 'a' and keep the dot on the 'i'.
        if(face){
            if(x<848 || x>970 || y<618 || y>668)return 0;
            if(x>=958){
                float dx=x-964.1f,dy=y-std::clamp(float(y),640.f,662.7f);
                float point=5.f-std::hypot(dx,y-625.f);
                return std::clamp(std::max(point,4.1f-std::hypot(dx,dy))+.5f,0.f,1.f);
            }
            if(y>=640 && y<=654 && x>=891 && x<=910){
                // The old 'o' and '-' touched at the small atlas scale.
                if(x>=895)return std::clamp(3.1f-std::hypot(x-std::clamp(float(x),899.7f,905.2f),y-647.25f),0.f,1.f);
            }
        }else{
            if(x<842 || x>984 || y<511 || y>564 ||
               (x>=939 && x<=969 && y<527))return 0;
            if(x>=970){
                float dx=x-976.5f,dy=y-std::clamp(float(y),520.4f,557.5f);
                return std::clamp(5.3f-std::hypot(dx,dy),0.f,1.f);
            }
            if(x>=886 && x<=910 && y>=526 && y<=565){
                // Reopen the counter and the gap between the e and d.
                float dx=x-897.6f,dy=y-546.2f;
                float outer=10.9f-std::hypot(dx,std::max(0.f,std::abs(dy)-6.15f));
                float above=std::hypot(dx,dy+5.9f)-3.92f;
                float below=std::hypot(dx-std::max(dx,0.f),dy-5.8f)-2.87f;
                return std::clamp(std::min({outer,above,below}),0.f,1.f);
            }
        }
        auto p=pixel(data,1024,x,y);
        float grey=(p.r+2.f*p.g+p.b)*.25f;
        return std::clamp((235-grey)/187.f,0.f,1.f)*p.a/255.f;
    }
    void word(const Bytes& data,bool face){
        int y0=face?608:501;
        for(int x=left;x<994;x++)for(int y=y0;y<y0+78;y++){
            float v=ink(data,x,y,face);
            if((x>=886 && x<=910) || x>=958){
                float nearInk=ink(data,x-1,y,face)+ink(data,x+1,y,face)+
                              ink(data,x,y-1,face)+ink(data,x,y+1,face);
                v=(v*3.f+nearInk)/7.f;
            }
            float alpha=v;
            // Keep a light keyline when removing the baked-in icon.
            for(int j=-8;j<=8 && alpha<1;j++)for(int i=-8;i<=8;i++){
                float s=ink(data,x+i,y+j,face);
                if(s<=0)continue;
                alpha=std::max(alpha,std::clamp(6.55f+s-std::sqrt(float(i*i+j*j)),0.f,1.f));
            }
            if(alpha<=0)continue;
            auto shade=[&](int paper,int colour){return uint8_t(paper+(colour-paper)*v+.5f);};
            put(x,y,{shade(250,35),shade(247,26),shade(245,30),uint8_t(alpha*255+.5f)});
        }
    }
    bool ready(const Bytes& src){
        if(!rgba.empty())return true;
        remaster::Image medal;
        if(!remaster::texture(medal,0xda0db3d8a03f6c4aULL,64,64,4,nullptr))return false;
        if(medal.pixels.valid())medal.rgba=medal.pixels.get();
        if(medal.w!=256 || medal.h!=256 || medal.rgba.size()!=256*256*4)return false;
        rgba.resize(width*height*2*4);
        word(src,false);
        word(src,true);
        // Accumulate in premultiplied space and restore straight alpha.
        auto icon=[&](int x0,int y0,int w,int h,auto sample){
            for(int x=0;x<w;x++)for(int y=0;y<h;y++){
                unsigned r=0,g=0,b=0,a=0;
                for(int j=0;j<4;j++)for(int i=0;i<4;i++){
                    Pixel p=sample((x*4+i+.5f)/(4*w),(y*4+j+.5f)/(4*h));
                    r+=p.r*p.a;g+=p.g*p.a;b+=p.b*p.a;a+=p.a;
                }
                if(a)put(x0+x,y0+y,{uint8_t(r/a),uint8_t(g/a),uint8_t(b/a),uint8_t((a+8)/16)});
            }
        };
        icon(993,494,76,76,[&](float x,float y){return pixel(medal.rgba,256,int(256*x),int(256*y));});
        icon(981,600,86,75,[&](float x,float y){
            int px=954+int(x*112),py=585+int(y*100);
            Pixel p=pixel(src,1024,px,py);
            if(px<984 && py>=602){
                const auto edge=pixel(src,1024,2019-px,py);
                float t=std::clamp((984-px)/7.f,0.f,1.f)*std::clamp((py-602)/7.f,0.f,1.f);
                if(py>642)t=std::min(t,std::clamp(978.0f-px,0.f,1.f));
                auto mix=[&](uint8_t a,uint8_t b){return uint8_t(a+(b-a)*t+.5f);};
                p={mix(p.r,edge.r),mix(p.g,edge.g),mix(p.b,edge.b),mix(p.a,edge.a)};
            }
            if(py<588 || (py<589 && px>980 && px<1040))p.a=0;
            float dx=std::abs(px-1009.5f);
            float lower=683.f-10.f*std::pow(dx/43.f,3.8f);
            float edge=std::min(lower-py,55.f-dx);
            if(py>642)p.a=uint8_t(p.a*std::clamp(edge,0.f,1.f));
            return p;
        });
        if(std::getenv("YKW3_TEST_DATA"))LOG("interface HD: legende Medal / Yo-kai");
        return true;
    }
    void apply(Bytes& src){
        if(src.size()!=1024*2048*4 || !ready(src))return;
        for(int x=0;x<width;x++)
            std::memcpy(&src[4*((x+left)*1024+top)],&rgba[4*x*height*2],height*2*4);
    }
};

// Eyepo's English service buttons contain two books cropped at the top
// and bottom. The red book is also baked under the S of "Swap Yo-kai".
// Keep the two original letterings and reuse complete Yo-kai Pad icons.
struct Services {
    static constexpr uint64_t page=0xd69531203f08d314ULL;
    static constexpr int y0=876,w=960,h=120;
    Bytes rgba;
    void put(int x,int y,Pixel p){
        std::memcpy(&rgba[4*(x*h+y-y0)],&p,4);
    }
    void book(const Bytes& atlas,int x0,int l,int t,int side){
        // Keep the entire dark contour and the alpha of the tilted covers.
        constexpr int n=104;
        for(int x=0;x<n;x++)for(int y=0;y<n;y++){
            unsigned a=0,r=0,g=0,b=0;
            for(int j=0;j<4;j++)for(int i=0;i<4;i++){
                auto p=Sheet::pixel(atlas,1024,l+((8*x+2*i+1)*side)/(8*n),t+((8*y+2*j+1)*side)/(8*n));
                r+=p.r*p.a;g+=p.g*p.a;b+=p.b*p.a;a+=p.a;
            }
            if(a)put(x0+x,884+y,{uint8_t(r/a),uint8_t(g/a),uint8_t(b/a),uint8_t((a+8)/16)});
        }
    }
    static float letter(const Bytes& src,int x,int y){
        if(x<480){
            if(x<214 || x>443 || y<909 || y>979)return 0;
        }else if(x<638 || x>932 || y<906 || y>976 || (x<723 && y>=960) ||
                 (x<641 && y<944))return 0;
        auto p=Sheet::pixel(src,1024,x,y);
        if(int(p.r)-p.b>60)return 0;
        float gray=(p.r+p.g*2.f+p.b)*.25f;
        return std::clamp((235-gray)/190.f,0.f,1.f)*p.a/255.f;
    }
    bool ready(const Bytes& src){
        if(!rgba.empty())return true;
        remaster::Image pad;
        if(!remaster::texture(pad,0x45beca816b589dd8ULL,256,512,4,nullptr))return false;
        if(pad.pixels.valid())pad.rgba=pad.pixels.get();
        if(pad.w!=1024 || pad.h!=2048 || pad.rgba.size()!=1024*2048*4)return false;
        rgba.resize(w*h*4);
        book(pad.rgba,82,912,16,188);
        book(pad.rgba,505,1364,14,184);
        for(int x=207;x<=939;x++)for(int y=899;y<=986;y++){
            if(x>450 && x<631)continue;
            float v=letter(src,x,y),alpha=v;
            for(int j=-7;j<=7 && alpha<1;j++)for(int i=-7;i<=7;i++){
                float s=letter(src,x+i,y+j);
                if(s<=0)continue;
                alpha=std::max(alpha,std::clamp(6.6f+s-std::sqrt(float(i*i+j*j)),0.f,1.f));
            }
            if(alpha<=0)continue;
            auto shade=[&](int paper,int colour){return uint8_t(paper+(colour-paper)*v+.5f);};
            int dx=x<480?-12:-6,dy=x<480?-7:-3;
            put(x+dx,y+dy,{shade(250,35),shade(247,26),shade(245,30),uint8_t(alpha*255+.5f)});
        }
        if(std::getenv("YKW3_TEST_DATA"))LOG("interface HD: services Diary / Swap Yo-kai");
        return true;
    }
    void apply(Bytes& src){
        if(src.size()!=1024*1024*4 || !ready(src))return;
        for(int x=0;x<w;x++)
            std::memcpy(&src[4*(x*1024+y0)],&rgba[4*x*h],h*4);
    }
};
} // namespace viewer_art
