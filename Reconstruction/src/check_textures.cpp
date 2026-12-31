// Compare the runtime's complete YHD output to an independent Python pixel stream
// and to a real RGBA8 upload + readback on the Vulkan device. No ROM writes or window.
#include "video/remaster.h"
#include "frontend/settings.h"
#include "platform.h"
#include <SDL3/SDL.h>
#include <zlib.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <fstream>
#include <fcntl.h>
#include <io.h>
#include <map>
#include <stdexcept>
#include <vector>
#include <cmath>
#include "log.h"
#include "video/gpu/legends.inc"
#include "edition.h"

struct Packet { uint64_t hash; uint16_t w,h,fmt,scale; };
static_assert(sizeof(Packet)==16);
struct Request { Packet p; remaster::Image img; };
static void check(bool valid,const char* why){if(!valid)throw std::runtime_error(why);}

struct TestGPU {
    SDL_GPUDevice *dev=nullptr;
    SDL_GPUTransferBuffer *upload=nullptr,*download=nullptr;
    Uint32 capacity=0;
    std::map<std::pair<Uint32,Uint32>,SDL_GPUTexture*> surfaces;
    ~TestGPU(){
        if(dev){
            SDL_WaitForGPUIdle(dev);
            for(auto& [key,tex]:surfaces) if(tex)SDL_ReleaseGPUTexture(dev,tex);
            if(upload)SDL_ReleaseGPUTransferBuffer(dev,upload);
            if(download)SDL_ReleaseGPUTransferBuffer(dev,download);
            SDL_DestroyGPUDevice(dev);
        }
        SDL_Quit();
    }
    void start(){
        check(SDL_Init(SDL_INIT_VIDEO),"initialisation SDL");
        dev=SDL_CreateGPUDevice(SDL_GPU_SHADERFORMAT_SPIRV,false,"vulkan");
        check(dev,"Vulkan");
        auto name=SDL_GetStringProperty(SDL_GetGPUDeviceProperties(dev),SDL_PROP_GPU_DEVICE_NAME_STRING,"inconnu");
        std::fprintf(stderr,"pilote=%s adaptateur=%s\n",SDL_GetGPUDeviceDriver(dev),name);
    }
    uint32_t verify(const remaster::Image& img,const std::vector<uint8_t>& reference){
        Uint32 w=img.w,h=img.h,n=w*h*4;
        auto& tex=surfaces[{w,h}];
        if(!tex){
            SDL_GPUTextureCreateInfo d{};
            d.type=SDL_GPU_TEXTURETYPE_2D;
            d.format=SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM;
            d.usage=SDL_GPU_TEXTUREUSAGE_SAMPLER;
            d.width=w;d.height=h;d.layer_count_or_depth=1;d.num_levels=1;
            d.sample_count=SDL_GPU_SAMPLECOUNT_1;
            tex=SDL_CreateGPUTexture(dev,&d);
            check(tex,"creation texture");
        }
        if(capacity<n){
            if(upload)SDL_ReleaseGPUTransferBuffer(dev,upload);
            if(download)SDL_ReleaseGPUTransferBuffer(dev,download);
            SDL_GPUTransferBufferCreateInfo t{};
            t.size=capacity=n;
            t.usage=SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD;
            upload=SDL_CreateGPUTransferBuffer(dev,&t);
            t.usage=SDL_GPU_TRANSFERBUFFERUSAGE_DOWNLOAD;
            download=SDL_CreateGPUTransferBuffer(dev,&t);
            check(upload && download,"tampons GPU");
        }
        auto ptr=SDL_MapGPUTransferBuffer(dev,upload,false);
        check(ptr,"acces envoi");
        std::memcpy(ptr,img.rgba.data(),n);
        SDL_UnmapGPUTransferBuffer(dev,upload);
        auto cmd=SDL_AcquireGPUCommandBuffer(dev);
        check(cmd,"commande");
        SDL_GPUTextureTransferInfo src{upload,0,w,h},dst{download,0,w,h};
        SDL_GPUTextureRegion region{};
        region.texture=tex;region.w=w;region.h=h;region.d=1;
        auto pass=SDL_BeginGPUCopyPass(cmd);
        check(pass,"envoi");
        SDL_UploadToGPUTexture(pass,&src,&region,false);
        SDL_EndGPUCopyPass(pass);
        pass=SDL_BeginGPUCopyPass(cmd);
        check(pass,"retour");
        SDL_DownloadFromGPUTexture(pass,&region,&dst);
        SDL_EndGPUCopyPass(pass);
        auto fence=SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);
        check(fence,"soumission");
        bool complete=SDL_WaitForGPUFences(dev,true,&fence,1);
        SDL_ReleaseGPUFence(dev,fence);
        check(complete,"attente");
        auto returned=static_cast<const uint8_t*>(SDL_MapGPUTransferBuffer(dev,download,false));
        check(returned,"acces retour");
        bool identical=std::memcmp(returned,reference.data(),n)==0;
        uint32_t crc=::crc32(0,returned,n);
        SDL_UnmapGPUTransferBuffer(dev,download);
        check(identical,"pixels differents apres retour GPU");
        return crc;
    }
};
static int run(){
    check(std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_PACK"),"profil d'essai requis");
    if(const char* item=std::getenv("YKW3_TEST_EDITION")){
        const int index=std::atoi(item);
        check(index>=1 && index<=4,"edition regionale");
        edition::selected=unsigned(index);
    }
    _setmode(_fileno(stdin),_O_BINARY);
    frontend::settings().hd_movies=false;
    frontend::settings().hd_textures=true;
    std::ifstream keys(platform::data_dir()/"requete.bin",std::ios::binary);
    std::ofstream out(platform::data_dir()/"verification.tsv");
    check(keys && out,"liste des ressources");
    out<<"hash\tw\th\tfmt\tfacteur\tcrc32\n";
    TestGPU gpu;
    gpu.start();
    std::deque<Request> queue;
    std::vector<uint8_t> reference;
    remaster::Image buttons,relay;
    size_t n=0;
    while(true){
        while(!keys.eof() && queue.size()<6){
            Packet p{};
            if(!keys.read(reinterpret_cast<char*>(&p),sizeof(p))){
                check(keys.eof() && keys.gcount()==0,"liste tronquee");break;
            }
            check(p.w && p.h && p.w<=2048 && p.h<=2048 && (p.scale==2||p.scale==4),"cle invalide");
            remaster::Image miss;
            check(!remaster::texture(miss,p.hash,p.w,p.h,0xffff,nullptr),"format ignore");
            check(!remaster::texture(miss,p.hash,p.w+1,p.h,p.fmt,nullptr),"largeur ignoree");
            check(!remaster::texture(miss,p.hash,p.w,p.h+1,p.fmt,nullptr),"hauteur ignoree");
            auto& current=queue.emplace_back();
            current.p=p;
            check(remaster::texture(current.img,p.hash,p.w,p.h,p.fmt,nullptr),"introuvable");
        }
        if(queue.empty())break;
        auto& [p,img]=queue.front();
        if(img.pixels.valid())img.rgba=img.pixels.get();
        size_t bytes=size_t(img.w)*img.h*4;
        check(!img.movie && !img.dual_movie && img.w==unsigned(p.w*p.scale) && img.h==unsigned(p.h*p.scale)
            && bytes==img.rgba.size(),"dimensions ou plan incorrect");
        reference.resize(bytes);
        check(std::fread(reference.data(),1,bytes,stdin)==bytes,"flux Python incomplet");
        check(std::memcmp(reference.data(),img.rgba.data(),bytes)==0,"decodage different");
        auto crc=gpu.verify(img,reference);
        if(p.hash==viewer_art::page){
            buttons.w=img.w;buttons.h=img.h;
            buttons.rgba=img.rgba;
        }else if(p.hash==viewer_art::Services::page){
            relay.w=img.w;relay.h=img.h;
            relay.rgba=img.rgba;
        }
        out<<std::hex<<p.hash<<std::dec<<'\t'<<p.w<<'\t'<<p.h<<'\t'<<p.fmt<<'\t'<<p.scale<<'\t'<<crc<<'\n';
        queue.pop_front();
        if(++n%1000==0){out.flush();std::fprintf(stderr,"controle %zu\n",n);}
    }
    check(n && std::fgetc(stdin)==EOF && std::feof(stdin),"fin de flux invalide");
    out.flush();check(bool(out),"fichier de sortie");
    remaster::stats();
    if(edition::selected) {
        // The foreign words and icons are composed in their checksummed
        // overlay. The GPU path above validates those pixels, too.
        check(!buttons.w && !relay.w,"English atlas loaded in a localized test");
        std::fprintf(stderr,"edition=%s images=%zu geometries=%zu\n",edition::current().code,n,gpu.surfaces.size());
        return 0;
    }
    // Check a separate copy of the atlas after the two label adjustments.
    // The full unmodified pack test above includes this texture as usual.
    check(buttons.w==1024 && buttons.h==2048,"page de commandes manquante");
    auto original=buttons.rgba;
    viewer_art::Sheet sheet;
    sheet.apply(buttons.rgba);
    check(original!=buttons.rgba,"legendes absentes");
    for(unsigned x=0;x<buttons.h;x++)for(unsigned y=0;y<buttons.w;y++){
        if(x>=832&&x<1080&&y>=480&&y<688){
            if(x>=1072)check(buttons.rgba[(x*buttons.w+y)*4+3]==0,"ancien pictogramme en bord de cellule");
            continue;
        }
        const size_t p=(x*buttons.w+y)*4;
        check(!std::memcmp(original.data()+p,buttons.rgba.data()+p,4),"debordement de legende");
    }
    auto reference_sheet=buttons.rgba;
    buttons.rgba=std::move(original);
    sheet.apply(buttons.rgba);
    check(reference_sheet==buttons.rgba,"variation du cache");
    auto check_crc=gpu.verify(buttons,reference_sheet);
    std::ofstream file(platform::data_dir()/"legendes.bin",std::ios::binary);
    file.write(reinterpret_cast<const char*>(sheet.rgba.data()),sheet.rgba.size());
    file.flush();check(bool(file),"export des legendes");
    std::fprintf(stderr,"legendes_gpu=%u\n",check_crc);
    check(relay.w==1024 && relay.h==1024,"page de services manquante");
    original=relay.rgba;
    viewer_art::Services services;
    services.apply(relay.rgba);
    check(original!=relay.rgba,"services absents");
    for(unsigned x=0;x<relay.h;x++)for(unsigned y=0;y<relay.w;y++){
        if(x<960&&y>=876&&y<996)continue;
        const size_t p=(x*relay.w+y)*4;
        check(!std::memcmp(original.data()+p,relay.rgba.data()+p,4),"debordement de service");
    }
    reference_sheet=relay.rgba;
    relay.rgba=std::move(original);
    services.apply(relay.rgba);
    check(reference_sheet==relay.rgba,"variation du cache des services");
    check_crc=gpu.verify(relay,reference_sheet);
    std::ofstream books(platform::data_dir()/"services.bin",std::ios::binary);
    books.write(reinterpret_cast<const char*>(services.rgba.data()),services.rgba.size());
    books.flush();check(bool(books),"export des services");
    std::fprintf(stderr,"services_gpu=%u\n",check_crc);
    std::fprintf(stderr,"images=%zu geometries=%zu\n",n,gpu.surfaces.size());
    return 0;
}
int main(){
    try{return run();}
    catch(const std::exception& e){std::fprintf(stderr,"controle interrompu %s %s\n",e.what(),SDL_GetError());return 2;}
}
