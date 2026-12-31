#include "desk.h"
#include <zstd.h>
#include <memory>
namespace gift {
struct Edit {const char* path;const unsigned char* data;size_t len,size,base;uint32_t crc;};
#include "patches.inc"
static bool mount(Dump& dump,uint64_t id){
 constexpr uint64_t en=0x00040000001d6800ull;
 if(id<en || id>en+1024 || id%256)return false;
 readingDesk=true;
 auto file=dump.romfs_file("yw_a.fa");
 readingDesk=false;
 if(!file)return false;
 auto read=[&](uint64_t o,void* out,uint64_t len){
    return o<=file->size && len<=file->size-o && dump.read_romfs(file->offset+o,out,len)==len;
 };
 auto arc=level5::read_arc0(read,file->size);
 if(!arc)return false;
 std::map<std::string,std::pair<std::string,uint64_t>> mine;
 std::map<std::string,std::vector<uint8_t>> buffers;
 std::unique_ptr<ZSTD_DCtx,decltype(&ZSTD_freeDCtx)> ctx(ZSTD_createDCtx(),ZSTD_freeDCtx);
 if(!ctx)return false;
 for(int i=0;i<4;i++){
    auto& e=edits[4*((id-en)/256)+i];
    auto it=arc->files.find(e.path);
    if(it==arc->files.end()||it->second.size!=e.base)return false;
    std::vector<uint8_t> base(e.base);
    if(!read(it->second.offset,base.data(),e.base))return false;
    uint32_t crc=~0u;
    for(uint8_t v:base){
        crc^=v;
        for(int j=0;j<8;j++)crc=(crc>>1)^((crc&1)?0xedb88320u:0);
    }
    if(~crc!=e.crc)return false;
    auto& bytes=buffers[e.path];bytes.resize(e.size);
    if(ZSTD_decompress_usingDict(ctx.get(),bytes.data(),e.size,e.data,e.len,base.data(),e.base)!=e.size)return false;
    mine[e.path]={e.path,e.size};
 }
 if(ZSTD_decompress(atlas,sizeof(atlas),images,sizeof(images))!=sizeof(atlas) ||
    ZSTD_decompress(list,sizeof(list),records,sizeof(records))!=sizeof(list))return false;
 auto pieces=level5::arc0_patch(*arc,mine);
 int count=0;
 for(auto& p:pieces)if(!p.file.empty()){
    auto it=buffers.find(p.file);
    if(it==buffers.end()||it->second.size()!=p.size)return false;
    p.bytes=std::move(it->second);p.file.clear();++count;
 }
 return count==4 && dump.replace_romfs_file("yw_a.fa",std::move(pieces));
}
}

