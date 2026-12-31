// Authored lettering, fonts and UI, applied after delta decoding on
// the worker that owns the surface. The source rows are transposed:
// the horizontal direction in an upright atlas is the GPU row index.
// All regions and checksums are validated before the first pixel write.
struct Lettering {
    struct Region {
        U64 hash;
        uint16_t w,h,format,scale,x,y,width,height;
        U32 before,after;
    };
    static_assert(sizeof(Region)==32);
    struct Piece { Region r; size_t at; };
    std::unordered_map<U64,std::vector<Piece>> panels;
    std::vector<uint8_t> rgb;
    bool load(const fs::path& path) {
        File f(path);
        if(f.length<sizeof(Header)+12 || f.length>16u*1024*1024 || !panels.empty())return false;
        Header head{};
        if(!f.f.read((char*)&head,sizeof head) || std::memcmp(head.magic,"YWHDSG01",8) ||
           !head.count || head.count>4096 || head.stride!=sizeof(Region))return false;
        std::vector<uint8_t> compressed;
        if(!f.read(sizeof(Header),U32(f.length-sizeof(Header)),compressed))return false;
        auto n=ZSTD_getFrameContentSize(compressed.data(),compressed.size());
        if(n<sizeof(Region)*head.count || n>64u*1024*1024 ||
           ZSTD_findFrameCompressedSize(compressed.data(),compressed.size())!=compressed.size())return false;
        Lettering parsed;
        parsed.rgb.resize(size_t(n));
        if(ZSTD_decompress(parsed.rgb.data(),size_t(n),compressed.data(),compressed.size())!=n)return false;
        size_t pos=0;
        for(U32 i=0;i<head.count;i++){
            Region r{};
            if(n-pos<sizeof(r))return false;
            std::memcpy(&r,parsed.rgb.data()+pos,sizeof(r));pos+=sizeof(r);
            if(!r.w || !r.h || r.w>1024 || r.h>1024 || (r.scale!=2 && r.scale!=4) || r.format>13 ||
                !r.width || !r.height || r.x+r.width>r.h*r.scale || r.y+r.height>r.w*r.scale)return false;
            const size_t bytes=size_t(r.width)*r.height*4;
            if(bytes>n-pos || crc32(0,parsed.rgb.data()+pos,uInt(bytes))!=r.after)return false;
            auto& pieces=parsed.panels[r.hash];
            for(auto& node:pieces){
                const auto& a=node.r;
                if(r.w!=a.w || r.h!=a.h || r.format!=a.format || r.scale!=a.scale)return false;
                if(a.x+a.width>r.x && r.x+r.width>a.x && a.y+a.height>r.y && r.y+r.height>a.y)return false;
            }
            pieces.push_back({r,pos});pos+=bytes;
        }
        if(pos!=n)return false;
        panels.swap(parsed.panels);rgb.swap(parsed.rgb);
        LOG("lettrage: planches=%zu zones=%u",panels.size(),head.count);
        return true;
    }
    int apply(const StaticEntry& tex,std::vector<uint8_t>& output) const {
        auto start=panels.find(tex.hash);
        if(start==panels.end())return 0;
        const size_t pitch=size_t(tex.w)*tex.scale*4;
        if(output.size()!=pitch*tex.h*tex.scale)return -1;
        for(const auto& item:start->second){
            const auto& r=item.r;
            if(tex.w!=r.w || tex.h!=r.h || tex.format!=r.format || tex.scale!=r.scale)return -1;
            const auto base=output.data()+pitch*r.x+4*r.y;
            U32 crc=0;
            for(unsigned x=0;x<r.width;x++)crc=crc32(crc,base+x*pitch,r.height*4);
            if(crc!=r.before)return -1;
        }
        for(const auto& item:start->second){
            const auto& r=item.r;
            auto base=output.data()+pitch*r.x+4*r.y;
            for(unsigned x=0;x<r.width;x++)
                std::memcpy(base+x*pitch,rgb.data()+item.at+x*r.height*4,r.height*4);
        }
        return int(start->second.size());
    }
};
