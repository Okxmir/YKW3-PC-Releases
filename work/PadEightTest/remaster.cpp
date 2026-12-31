// Private Yo-kai Watch 3 remaster. Read-only, indexed, bounded decoding. The game still owns its clock,
// draw order, vertices, audio, guest textures and the YUV conversion. Only the sampled pixels change.
#include "video/remaster.h"
#include "video/hd_decode.h"
#include "video/hd_shortcuts.h"
#include "video/hd_watch.h"
#include "trial.h"
#include "pad_eight.h"
#include "edition.h"
#include "frontend/settings.h"
#include "platform.h"
#include "read_cache.h"
#if defined(_M_X64) || defined(__SSE2__)
#include <emmintrin.h>
#endif
#include "log.h"
#include <SDL3/SDL.h>
#include <zstd.h>
#include <zlib.h>
#include <turbojpeg.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <fstream>
#include <map>
#include <condition_variable>
#include <thread>
#include <deque>
#include <limits>
#include <mutex>
#include <memory>
#include <tuple>
#include <unordered_map>
#include <vector>

namespace remaster {
namespace fs=std::filesystem;
fs::path directory() {
    if (const char *p=std::getenv("YKW3_PACKS")) return fs::path(reinterpret_cast<const char8_t*>(p));
    if (const char *p=std::getenv("YKW3_TEST_PACK")) return fs::path(reinterpret_cast<const char8_t*>(p));
    const char *path=SDL_GetBasePath();
    return (path?fs::path(reinterpret_cast<const char8_t*>(path)):fs::current_path()) / "HD";
}
namespace {
using U32=uint32_t;
using U64=uint64_t;
struct Triple {
    U64 y,u,v;
    bool operator==(const Triple&) const=default;
};
struct KeyHash {
    size_t operator()(const Triple& t) const noexcept {
        return size_t((t.y^((t.u<<13)|(t.u>>51))) * 0x9e3779b97f4a7c15ULL + t.v);
    }
};
struct Header { char magic[8]; U32 count, stride; };
struct StaticEntry { U64 hash; uint16_t w,h,format,scale; U64 offset; U32 size,flags; };
// Pack dimensions stay unchanged. Cache reservations and uploads use the
// final dimensions after the watch-specific second pass.
static unsigned outputScale(const StaticEntry& r){
    return hd::watch::applies(r.hash,r.w,r.h,r.format,r.scale)?8u:r.scale;
}
struct MovieEntry { Triple key; U64 offset; U32 size,id,part,crc; };
struct TimeRow { Triple key; uint8_t level[192]; };
static_assert(sizeof(Header)==16 && sizeof(StaticEntry)==32 && sizeof(MovieEntry)==48 && sizeof(TimeRow)==216);
struct File {
    std::ifstream f;
    std::mutex io;
    std::string name;
    U64 length;
    explicit File(const fs::path& path) : f(platform::open_asset(path,std::ios::binary|std::ios::ate)),name(path.filename().string()) {
        auto n=f.tellg(); length=n<0?0:U64(n); f.seekg(0);
    }
    bool valid(U64 offset,U32 n,U64 first) const {
        return offset>=first && n>0 && n<=96u*1024*1024 && offset<=length && n<=length-offset;
    }
    bool read(U64 offset,U32 n,std::vector<uint8_t>& b) {
        b.resize(n);
        std::lock_guard lk(io);
        f.clear(); f.seekg(std::streamoff(offset));
        return bool(f.read((char*)b.data(),n));
    }
};
#include "lettering.inc"
template<class T> struct Record { T entry; File* file; };
struct Time {
    TimeRow row;
    int next=-1;
    U32 frame;
    bool twoPlanes=false;
};
struct Slot {
    U64 rgb=0;
    Triple key{};
    bool dual=false;
    bool splitVideo=false;
    U64 observed=0;
};
U64 digest(const uint8_t *p,size_t n,size_t stride=0) {
    // All buffers here consist of a whole number of 8-byte words. RGB has 30 rows of 8x8 tiles.
    U64 h=0xcbf29ce484222325ULL;
    const size_t unit=stride?9600:n;
    for (size_t j=0;j<n;j+=unit,p+=stride)
        for(size_t i=0;i<unit;i+=8){
            U64 word; std::memcpy(&word,p+i,8);
            h=(h^word)*0x100000001b3ULL;
            h^=h>>29;
        }
    return h;
}
bool similar(const uint8_t *y,const TimeRow& row){
    int diff=0;
    for(int by=0;by<12;by++) for(int bx=0;bx<16;bx++){
        int sy=0;
        for(int dy=0;dy<20;dy++){
            const uint8_t *q=y+(by*20+dy)*400+bx*25;
            for(int x=0;x<25;x++) sy+=q[x];
        }
        int err=std::abs((sy+250)/500-int(row.level[by*16+bx]));
        if(err>16) return false;
        diff+=err;
        if(diff>256) return false;
    }
    return true;
}
bool test(){ static const bool active=std::getenv("YKW3_TEST_DATA")!=nullptr; return active; }
struct Library {
    bool enabled=false, cinema=false;
    using Resource=Record<StaticEntry>;
    using Frame=Record<MovieEntry>;
    std::vector<std::unique_ptr<File>> files;
    std::unordered_multimap<U64,Resource> images;
    Lettering lettering;
    std::unordered_map<Triple,Frame,KeyHash> frames;
    std::unordered_map<Triple,int,KeyHash> first;
    std::unordered_map<Triple,Triple,KeyHash> confirmed;
    // Black images, among others, can be identical in different streams.
    // Store additional successors only when the previous image is shared.
    std::unordered_multimap<Triple,int,KeyHash> branches;
    std::vector<Time> time;
    std::array<Slot,64> ring{};
    std::mutex guard,traceLock;
    // The title supplies YUV data several frames before sampling the GPU texture.
    // Decode the indexed JPEG in that interval. One worker owns the movie streams
    // and decoder. There is no independent playback clock or audio resampling.
    struct Decoded {
        Triple key{};
        std::shared_ptr<std::vector<uint8_t>> rgb;
        enum {Empty,Queued,Running,Ready,Failed} state=Empty;
        U64 order=0;
        unsigned users=0;
    };
    std::mutex plansLock;
    std::condition_variable plansCV;
    std::array<Decoded,16> plans{};
    std::deque<Decoded*> waiting;
    std::thread worker;
    bool stop=false;
    U64 order=0;
    std::atomic<U64> readAhead{0},requested{0},alreadyReady{0},missed{0};
    std::vector<uint8_t> filmBytes,filmScratch;
    int pos=0,previous[2]={-1,-1};
    // Resolve dimensions immediately so the GPU can bind the correct view.
    // The title issues many draws for one map in a single list. Decode independent
    // surfaces in parallel up to the exact upload barrier, never show low-res proxies.
    using Pixels=std::vector<uint8_t>;
    struct Job {
        Resource resource;
        std::promise<Pixels> pixels;
    };
    std::mutex jobsLock;
    std::condition_variable jobsCV;
    bool stopJobs=false;
    std::deque<Job> jobs;
    std::deque<Job> warmJobs;
    std::unordered_map<const Resource*,std::future<Pixels>> warmed;
    std::vector<const Resource*> deferred;
    size_t warmFree=0;
    std::vector<std::thread> readers;
    std::atomic<U64> scheduled{0};
    Pixels image_data(const Resource &item) {
        const auto &r=item.entry;
        thread_local Pixels compressed;
        const size_t row=size_t(r.w)*r.scale*4;
        const size_t n=row*r.h*r.scale;
        if(!item.file->read(r.offset,r.size,compressed)){
            ++failed; return {};
        }
        Pixels result(n);
        thread_local hd::Reader planes;
        if(!hd::texture(compressed.data(),compressed.size(),r.flags,result.data(),row,n,planes)){
            ++failed; return {};
        }
        int signs=lettering.apply(r,result);
        if(signs>=0 && hd::pad_eight::apply(r.hash,r.w,r.h,r.format,r.scale,result) && test())
            LOG("HD Pad: 8 icons, 10 slots");
        if(signs>=0 && r.scale==4 && hd::shortcuts::matches(r.hash,r.w,r.h,r.format)){
            if(r.hash!=hd::shortcuts::clockSheet)hd::trial::apply(r.hash,r.w,result);
            if(test())LOG("HD shortcuts: %016llx",(unsigned long long)r.hash);
        }
        if(outputScale(r)!=r.scale)hd::watch::expand(result,signs>=0);
        if(signs<0){
            ++failed;
            LOG("lettrage: planche differente, version de base conservee %016llx",(unsigned long long)r.hash);
        }
        if(test()){
            if(signs>0)LOG("lettrage: image=%016llx zones=%d",(unsigned long long)r.hash,signs);
            std::lock_guard logLock(traceLock);
            if(trace.is_open())trace<<"image\t"<<item.file->name<<'\t'<<std::hex<<r.hash<<std::dec<<'\t'<<r.w*outputScale(r)<<'\t'<<r.h*outputScale(r)<<'\n';
        }
        ++hits; return result;
    }
    void image_worker(bool prefetch) {
        for(;;) {
            Job j{};
            {
                std::unique_lock lk(jobsLock);
                // Only one reader does speculative work. All readers handle live requests.
                jobsCV.wait(lk,[this,prefetch]{return stopJobs||!jobs.empty()||(prefetch&&!warmJobs.empty());});
                if(stopJobs && jobs.empty())return;
                auto& queue=jobs.empty()?warmJobs:jobs;
                j=std::move(queue.front());
                queue.pop_front();
            }
            try {j.pixels.set_value(image_data(j.resource));}
            catch(...) {++failed;j.pixels.set_value(Pixels{});}
        }
    }
    // Optional local trace of repeatedly used UI art. The same decode and
    // lettering path is used. Hand ownership to the first upload, don't keep
    // a second copy of the pixels afterwards. Never queue movie planes.
    // Called with jobsLock held. Only the render thread manages the hints.
    // Reuse the same bounded budget as uploads take ownership of decoded art.
    void fill_hints(){
        const auto queued=warmJobs.size();
        std::erase_if(deferred,[this](const Resource* item){
            const auto& r=item->entry;
            const size_t bytes=size_t(r.w)*r.h*outputScale(r)*outputScale(r)*4;
            if(bytes>warmFree)return false;
            warmFree-=bytes;
            warmJobs.push_back(Job{*item,{}});
            warmed.emplace(item,warmJobs.back().pixels.get_future());
            return true;
        });
        if(warmJobs.size()!=queued)jobsCV.notify_all();
    }
    void warm_ui(){
        if(readers.size()<2)return;
        std::ifstream hints(platform::data_dir()/"WarmUI.txt");
        const int ram=SDL_GetSystemRAM();
        const size_t budget=(ram<=8192 ? 48u : 96u)<<20;
        warmFree=budget;
        U64 hash;
        std::unique_lock lock(jobsLock);
        for(unsigned i=0;i<64 && hints>>std::hex>>hash;++i){
            auto it=images.find(hash);
            if(it==images.end() || std::find(deferred.begin(),deferred.end(),&it->second)!=deferred.end())continue;
            const auto& r=it->second.entry;
            if(r.format==1 && r.w==512 && (r.h==512 || r.h==256))continue;
            auto& name=it->second.file->name;
            if(name!="Fonts.yhd" && name!="Interface.yhd" && name!="Translation.yhd")continue;
            if(size_t(r.w)*r.h*outputScale(r)*outputScale(r)*4<=budget)deferred.push_back(&it->second);
        }
        fill_hints();
        if(!warmJobs.empty()){
            LOG("cache: UI %zu textures, %zu MiB, %zu deferred",warmJobs.size(),(budget-warmFree)>>20,deferred.size());
        }
    }
    tjhandle decoder=nullptr;
    std::atomic<U64> count{0},hits{0},matched{0},estimated{0},calibrated{0},missing{0},failed{0},movies{0};
    std::vector<char> trace_buffers[4];
    std::ofstream trace,seq,witness,schedule,transfers;
    unsigned witnessCount=0;
    Library() {
        bool orig=std::getenv("YKW3_ORIGINAL")!=nullptr;
        enabled=!orig && frontend::settings().hd_textures;
        cinema=!orig && frontend::settings().hd_movies;
        auto dir=directory();
        std::error_code ec;
        std::vector<fs::path> paths;
        auto collect=[&](const fs::path& folder){
            std::error_code err;
            for(fs::directory_iterator it(folder,err);!err && it!=fs::directory_iterator();it.increment(err))
                if(it->is_regular_file(err) && !it->is_symlink(err))paths.push_back(it->path());
            if(err && (enabled || cinema)) {
                ++failed;
                LOG("remaster: dossier HD inaccessible (%d)",err.value());
            }
        };
        if(fs::is_directory(dir/"Common",ec)){
            collect(dir/"Common");
            const auto commonCount=paths.size();
            const auto local=dir/"Languages"/edition::current().code;
            if(enabled || cinema) {
                // Use a closed list. Partial transfers, receipts and stray files
                // in the selected folder must not become texture overrides.
                const auto prefix=std::string{"yw3_evop_0103_"}+edition::current().code;
                auto addLocal=[&](const std::string& n,bool required){
                    auto file=local/n;
                    if(fs::is_regular_file(file,ec) && !fs::is_symlink(file,ec))paths.push_back(file);
                    else if(required)fatal("The %s HD pack is incomplete. Open Builder.exe to finish setup.",edition::current().label);
                };
                if(enabled) {
                    addLocal("Translation.yhd",true);
                    addLocal("Graphics.yhp",!test());
                }
                if(cinema) {
                    addLocal(prefix+".yhv",true);
                    addLocal(prefix+".yht",true);
                    addLocal(prefix+".yvc",!test());
                }
            }
            LOG("packs: edition=%s commun=%zu locale=%zu",edition::current().code,commonCount,paths.size()-commonCount);
        } else if(!edition::selected) {
            collect(dir); // Original one-language builds and the standalone asset verifier.
        } else if(enabled || cinema) {
            fatal("Open Builder.exe to prepare this edition.");
        }
        std::sort(paths.begin(),paths.end());
        for(const auto& path:paths) {
            if(path.extension()==".yhd" && enabled) add<StaticEntry>(path,"YWHDTX02");
            if(enabled && path.filename()=="Graphics.yhp" && !lettering.load(path)){
                ++failed;LOG("lettrage: fichier invalide, packs de base conserves");
            }
            if(path.extension()==".yhv" && cinema) add<MovieEntry>(path,"YWHDFM02");
        }
        if(!frames.empty()) {
            for(const auto& p:paths) if(p.extension()==".yht") timing(p);
            // The console decoder and FFmpeg can round individual blocks
            // differently. Only link the time codes of verified pairs. The
            // game reads the actual console-derived pixels from a YVC, never
            // an approximate image from the other decoder under this key.
            static constexpr struct Variant {Triple in,out;} variants[]={
#include "film_matches.inc"
            };
            for(const auto &pair:variants)
                if(frames.contains(pair.out) && !frames.contains(pair.in))
                    confirmed.emplace(pair.in,pair.out);
            static constexpr struct LocalVariant {unsigned edition;Triple in,out;} byEdition[]={
#include "film_langues.inc"
            };
            for(const auto& row:byEdition)
                if(row.edition==edition::selected && frames.contains(row.out) && !frames.contains(row.in))
                    confirmed.emplace(row.in,row.out);
            for(const auto& p:paths) if(p.extension()==".yvc")
                add<MovieEntry>(p,"YWHDVC02",true);
            decoder=tjInitDecompress();
            if(decoder)worker=std::thread([this]{decode_worker();});
        }
        if (test()) {
            // Instrumentation should not add a disk write to every display list.
            int k=0;
            for(auto* file : {&trace,&seq,&schedule,&transfers}){
                auto& page=trace_buffers[k++];
                page.resize(std::getenv("YKW3_TIMED_VIDEO")?2*1024*1024:128*1024);
                file->rdbuf()->pubsetbuf(page.data(),page.size());
            }
            trace.open(platform::data_dir()/"loading.tsv");
            seq.open(platform::data_dir()/"cinema.tsv");
            schedule.open(platform::data_dir()/"instants.tsv");
            if(std::getenv("YKW3_TEST_SOUND"))transfers.open(platform::data_dir()/"projection.tsv");
            if(std::getenv("YKW3_TEST_PLANES"))witness.open(platform::data_dir()/"video.yuv",std::ios::binary);
        }
        if(!images.empty() && !std::getenv("YKW3_SERIAL_TEXTURES")) {
            int n=std::clamp(int(std::thread::hardware_concurrency())/4,1,5);
            for(int i=0;i<n;++i){
                try{readers.emplace_back([this,i]{image_worker(i==0);});}
                catch(...){break;}
            }
        }
        LOG("remaster: fichiers=%zu textures=%zu plans=%zu chronologie=%zu jpeg=%d",files.size(),images.size(),frames.size(),time.size(),int(decoder!=nullptr));
        warm_ui();
    }
    ~Library(){
        {std::lock_guard lk(jobsLock);stopJobs=true;}
        jobsCV.notify_all();
        for(auto& thread:readers)if(thread.joinable())thread.join();
        { std::lock_guard lk(plansLock); stop=true; }
        plansCV.notify_all();
        if(worker.joinable())worker.join();
        if(decoder)tjDestroy(decoder);
    }
    template<class T> void add(const fs::path& path,const char *magic,bool direct=false) {
        auto file=std::make_unique<File>(path);
        Header hdr{};
        if(!file->f.read((char*)&hdr,sizeof hdr) || std::memcmp(hdr.magic,magic,8) ||
           !hdr.count || hdr.count>90000 || hdr.stride!=sizeof(T)){
            LOG("remaster: entete ignoree %s",file->name.c_str()); return;
        }
        U64 start=sizeof hdr+U64(hdr.count)*sizeof(T);
        std::vector<T> rows(hdr.count);
        if(!file->f.read((char*)rows.data(),std::streamsize(hdr.count*sizeof(T)))) return;
        for(const auto& r:rows){
            if(!file->valid(r.offset,r.size,start))continue;
            if constexpr (std::is_same_v<T,StaticEntry>){
                if (!r.w||!r.h||r.w>1024||r.h>1024||(r.scale!=2&&r.scale!=4)||r.format>13||(r.flags!=1 && r.flags!=2))continue;
                images.emplace(r.hash,Resource{r,file.get()});
            } else {
                if(r.size>8*1024*1024 || r.part>1)continue;
                if(direct){
                    const auto alt=confirmed.find(r.key);
                    if(alt==confirmed.end())continue;
                    const auto source=frames.find(alt->second);
                    if(source==frames.end())continue;
                    auto orig=path.filename();
                    orig.replace_extension(".yhv");
                    // When a reference is shared between films its first
                    // physical copy can belong to a different archive.
                    if(!branches.contains(alt->second) &&
                       (source->second.file->name!=orig.string() ||
                        source->second.entry.part!=r.part || source->second.entry.id!=r.id))continue;
                }
                frames.try_emplace(r.key,Frame{r,file.get()});
            }
        }
        files.push_back(std::move(file));
    }
    void timing(fs::path p) {
        std::ifstream f(p,std::ios::binary);
        Header hdr{};
        if(!f.read((char*)&hdr,sizeof hdr)||std::memcmp(hdr.magic,"YWHDTM02",8)||hdr.count>30000||
           (hdr.stride!=1 && hdr.stride!=2))return;
        p.replace_extension(".yhv");
        if(std::none_of(files.begin(),files.end(),[&](const auto& fp){return fp->name==p.filename().string();}))return;
        int n=int(hdr.count*hdr.stride);
        if (time.size()+size_t(n)>180000) return;
        int base=int(time.size());
        for (int i=0;i<n;++i){
            Time t{};
            if(!f.read((char*)&t.row,sizeof(t.row)))break;
            t.next=i+int(hdr.stride)<n?base+i+int(hdr.stride):-1;
            t.frame=U32(i)/hdr.stride;
            t.twoPlanes=hdr.stride==2;
            const auto [it,inserted]=first.try_emplace(t.row.key,int(time.size()));
            if(!inserted){
                if(!branches.contains(t.row.key))branches.emplace(t.row.key,time[it->second].next);
                if(t.next>=0)branches.emplace(t.row.key,t.next);
            }
            time.push_back(t);
        }
    }
    int follow(int prev,int next,const uint8_t* y){
        if(prev<0)return -1;
        const Triple last=time[prev].row.key;
        auto options=branches.equal_range(last);
        if(options.first==options.second)return next>=0 && similar(y,time[next].row)?next:-1;
        int choice=-1;
        for(auto it=options.first;it!=options.second;++it){
            int candidate=it->second;
            if(candidate<0 || candidate>=int(time.size()))continue;
            if(choice>=0 && time[choice].row.key==time[candidate].row.key)continue;
            if(!similar(y,time[candidate].row))continue;
            if(choice>=0)return -1; // Ambiguous. Fall back to the game image.
            choice=candidate;
        }
        return choice;
    }
    void register_frame(unsigned channel,unsigned total,const uint8_t* y,const uint8_t* u,const uint8_t* v,const uint8_t* rgb) {
        Triple key{digest(y,96000),digest(u,24000),digest(v,24000)};
        const auto decoded=key;
        std::lock_guard lk(guard);
        int next=previous[channel]>=0?time[previous[channel]].next:-1;
        if(next>=int(time.size()))next=-1;
        bool mapped=false;
        if(frames.contains(key)){
            auto alternate=confirmed.find(key);
            if(alternate!=confirmed.end()){
                key=alternate->second;
                mapped=true;
                ++calibrated;
            }
        }
        auto fit=first.find(key);
        bool approx=false;
        if(next>=0 && time[next].row.key==key) previous[channel]=next;
        else if(fit!=first.end())previous[channel]=fit->second;
        else if((next=follow(previous[channel],next,y))>=0){
            // FFmpeg and the game can round individual Mobiclip blocks differently. Only continue
            // along the same timeline for visually consistent Y planes. Never guess by elapsed time.
            key=time[next].row.key;
            previous[channel]=next; estimated++; approx=true;
        } else previous[channel]=-1;
        // 'key' describes the exact temporal position. 'physical' selects
        // the JPEG produced from the very bytes supplied by this decoder.
        const Triple physical=mapped?decoded:key;
        bool found=frames.contains(physical);
        if(found){
            matched++;
            std::lock_guard pl(plansLock);
            queue(physical,false);
        }else missing++;
        if(seq.is_open()){
            // Raw and resolved Y/U/V signatures keep two different checks
            // separate: the guest Mobiclip decoder and the chosen HD frame.
            seq<<++count<<'\t'<<channel<<'\t'<<found<<'\t'<<(mapped?2:int(approx))<<'\t'
               <<(previous[channel]>=0?int(time[previous[channel]].frame):-1)<<'\t'
               <<decoded.y<<'\t'<<decoded.u<<'\t'<<decoded.v<<'\t'
               <<key.y<<'\t'<<key.u<<'\t'<<key.v<<'\n';
            if(schedule.is_open())schedule<<count.load()<<'\t'<<SDL_GetTicksNS()<<'\n';
            if(witness.is_open() && (approx||mapped||!found) && witnessCount<4096) {
                ++witnessCount;
                const uint32_t line=uint32_t(count);
                witness.write(reinterpret_cast<const char*>(&line),sizeof line);
                witness.write(reinterpret_cast<const char*>(y),96000);
                witness.write(reinterpret_cast<const char*>(u),24000);
                witness.write(reinterpret_cast<const char*>(v),24000);
            }
        }
        bool split=previous[channel]>=0 && time[previous[channel]].twoPlanes;
        ring[pos]={digest(rgb,288000),physical,total==2,split,seq.is_open()?count.load():0};
        pos=(pos+1)%int(ring.size());
    }
    Slot lookup(const uint8_t *raw,size_t stride){
        U64 d=digest(raw,288000,stride);
        std::lock_guard lk(guard);
        for(int k=1;k<=64;k++){
            const auto &s=ring[(pos+64-k)%64];
            if (s.rgb==d) return s;
        }
        return {};
    }
    Decoded* queue(const Triple& k,bool urgent) {
        Decoded* p=nullptr;
        for(auto& d:plans){
            if(d.state!=Decoded::Empty && d.key==k) {
                d.order=++order;
                if(d.state==Decoded::Queued && urgent) {
                    std::erase(waiting,&d);
                    waiting.push_front(&d);
                }
                return &d;
            }
            if(d.state==Decoded::Running || d.users)continue;
            if(!p||p->order>d.order)p=&d;
        }
        if(!p)return nullptr;
        if(p->state==Decoded::Queued)std::erase(waiting,p);
        p->key=k;p->order=++order;p->state=Decoded::Queued;
        if(urgent)waiting.push_front(p);else waiting.push_back(p);
        plansCV.notify_one();
        return p;
    }
    bool decode(Decoded& plan){
        const auto it=frames.find(plan.key);
        if(it==frames.end())return false;
        const auto &r=it->second.entry;
        if(!it->second.file->read(r.offset,r.size,filmBytes) || crc32(0,filmBytes.data(),r.size)!=r.crc)return false;
        int w=0,h=0,sub=0,space=0;
        if(!hd::movie(filmBytes,filmScratch))return false;
        if(tjDecompressHeader3(decoder,filmBytes.data(),static_cast<unsigned long>(filmBytes.size()),&w,&h,&sub,&space)!=0 || w!=1600 || h!=960)return false;
        // Prepare the final pitch once on the read-ahead worker. Reuse
        // storage unless the GPU command list still holds the old pixels.
        constexpr auto pitch=MoviePlanes::pitch;
        if(!plan.rgb || plan.rgb.use_count()!=1)
            plan.rgb=std::make_shared<Pixels>(MoviePlanes::bytes);
        auto dst=plan.rgb->data();
        if(tjDecompress2(decoder,filmBytes.data(),static_cast<unsigned long>(filmBytes.size()),dst,w,pitch,h,TJPF_RGBA,
                         TJFLAG_FASTDCT|TJFLAG_STOPONWARNING)!=0)return false;
        for(int row=0;row<h;row++)
            std::memcpy(dst+row*pitch+w*4,dst+row*pitch+(w-1)*4,4);
        // Fades can make a 240-line and 256-line split indistinguishable.
        // Duplicate the last line throughout the guard area in either case.
        for(int row=h;row<1024;row++)
            std::memcpy(dst+row*pitch,dst+(h-1)*pitch,pitch);
        return true;
    }
    void decode_worker(){
        std::unique_lock lock(plansLock);
        for(;;){
            plansCV.wait(lock,[&]{return stop||!waiting.empty();});
            if(stop)return;
            Decoded *p=waiting.front();waiting.pop_front();
            p->state=Decoded::Running;
            lock.unlock();
            bool ok=false;
            try { ok=decode(*p); } catch(...) { ok=false; }
            lock.lock();
            p->state=ok?Decoded::Ready:Decoded::Failed;
            if(ok)readAhead++;else missed++;
            plansCV.notify_all();
        }
    }
    bool picture(const Slot& slot,MoviePlanes::Plane& result) {
        const auto it=frames.find(slot.key);
        if(!slot.rgb||it==frames.end()||!decoder)return false;
        std::unique_lock lock(plansLock);
        Decoded* p=queue(slot.key,true);
        if(!p)return false;
        p->users++;
        requested++;
        if(p->state==Decoded::Ready)alreadyReady++;
        plansCV.wait(lock,[&]{return stop||p->state==Decoded::Ready||p->state==Decoded::Failed;});
        const bool ok=p->state==Decoded::Ready;
        if(ok)result=p->rgb;
        p->users--;
        lock.unlock();
        if(ok && test()){
            std::lock_guard logLock(traceLock);
            const auto &r=it->second.entry;
            if(trace.is_open())trace<<"film\t"<<it->second.file->name<<'\t'<<r.id<<'\t'<<r.part<<'\n';
        }
        return ok;
    }
    bool movie(Image& out,U64 hash,unsigned w,unsigned h,const uint8_t* raw){
        if(!cinema||!decoder||w!=512||(h!=512&&h!=256))return false;
        Slot a=lookup(raw,w*24);
        if(!a.rgb||!frames.contains(a.key))return false;
        unsigned y2=256;
        Slot b{};
        // A 512-square allocation can also contain a single movie frame.
        // Never mistake the empty half for a recently decoded black frame.
        if(h==512 && (a.dual || a.splitVideo ||
               std::any_of(raw+size_t(w)*3*240,raw+size_t(w)*3*496,[](uint8_t v){return v!=0;}))) {
            b=lookup(raw+size_t(w)*3*y2,w*24);
            if(!b.rgb){y2=240;b=lookup(raw+size_t(w)*3*y2,w*24);}
        }
        MoviePlanes views;
        if(!picture(a,views.upper)){failed++;return false;}
        if(h==512){
            if(!b.rgb)b=a,y2=256;
            views.split=4*y2;
            if(a.key==b.key)views.lower=views.upper;
            else if(!picture(b,views.lower)){failed++;return false;}
        }
        if(out.stage_movie)out.planes=std::move(views);
        else {
            out.rgba.resize(views.size());
            views.copy(out.rgba.data());
        }
        if(transfers.is_open()){
            // Relate the guest texture used by the top display to the
            // conversion that supplied its pixels. No choice by wall time.
            std::lock_guard lock(traceLock);
            transfers<<hash<<'\t'<<a.observed<<'\t'<<b.observed<<'\n';
        }
        out.movie=true;out.dual_movie=a.dual||b.dual;
        out.w=w*4;out.h=h*4;
        movies++;
        return true;
    }
    bool replace(Image& out,U64 hash,unsigned w,unsigned h,unsigned fmt,const uint8_t* raw){
        if(fmt==1 && w==512 && (h==512||h==256) && movie(out,hash,w,h,raw))return true;
        if(!enabled)return false;
        auto range=images.equal_range(hash);
        for(auto it=range.first;it!=range.second;++it){
            const auto &r=it->second.entry;
            if(r.w!=w||r.h!=h||r.format!=fmt)continue;
            out.w=w*outputScale(r);out.h=h*outputScale(r);
            if(!warmed.empty()){
                auto warm=warmed.find(&it->second);
                if(warm!=warmed.end()){
                    // A hint requested before its turn must not block behind
                    // the entire speculative queue. Keep the original promise.
                    {
                        std::lock_guard lock(jobsLock);
                        auto pending=std::find_if(warmJobs.begin(),warmJobs.end(),[&](const Job& j){
                            return j.resource.file==it->second.file && j.resource.entry.offset==r.offset;
                        });
                        if(pending!=warmJobs.end()){
                            jobs.push_front(std::move(*pending));
                            warmJobs.erase(pending);
                            jobsCV.notify_one();
                        }
                        out.pixels=std::move(warm->second);
                        warmed.erase(warm);
                        warmFree+=size_t(out.w)*out.h*4;
                        if(!deferred.empty())fill_hints();
                    }
                    return true;
                }
            }
            if(!deferred.empty())std::erase(deferred,&it->second);
            if(!readers.empty() && size_t(out.w)*out.h>=32768) {
                std::unique_lock q(jobsLock);
                if(jobs.size()<32) {
                    Job j{it->second,{}};
                    out.pixels=j.pixels.get_future();
                    jobs.push_back(std::move(j));
                    q.unlock();
                    scheduled++;
                    jobsCV.notify_one();
                    return true;
                }
            }
            out.rgba=image_data(it->second);
            return !out.rgba.empty();
        }
        return false;
    }
};
Library& library(){static Library db;return db;}
} // namespace
void MoviePlanes::copy(uint8_t *dst) const {
    // All reads are from cached host memory. No CPU readback from a
    // mapped GPU upload is needed, even for a repeated lower image.
    const size_t top=lower?size_t(pitch)*split:bytes;
    std::memcpy(dst,upper->data(),top);
    if(!lower)return;
    std::memcpy(dst+top,lower->data(),bytes);
    if(top<bytes)std::memcpy(dst+top+bytes,lower->data()+top,bytes-top);
}
void converted(unsigned w,unsigned h,const std::vector<uint8_t>& y,const std::vector<uint8_t>& u,
               const std::vector<uint8_t>& v,const std::vector<uint8_t>& rgb) {
    if(w!=400||(h!=240 && h!=480)||y.size()!=w*h||u.size()!=w*h/4||v.size()!=w*h/4||rgb.size()!=w*h*3)return;
    auto& db=library();
    // Build matching surfaces from the user's own guest decoder. The worker
    // only records known discrepancies, never a gameplay session or audio.
    if(test() && std::getenv("Y3_COLLECT")) {
        struct Capture {
            std::unordered_map<Triple,uint32_t,KeyHash> wanted;
            std::ofstream output;
            Capture() {
                const auto dir = platform::data_dir();
                std::ifstream src(dir/"frames.idx",std::ios::binary);
                Triple k{};
                while(src.read(reinterpret_cast<char*>(&k),sizeof(k)) && wanted.size()<4096)
                    wanted.emplace(k,uint32_t(wanted.size()));
                output.open(dir/"frames.raw",std::ios::binary);
            }
            void frame(const uint8_t *y,const uint8_t *u,const uint8_t *v){
                if(wanted.empty())return;
                Triple k{digest(y,96000),digest(u,24000),digest(v,24000)};
                auto it=wanted.find(k);
                if(it==wanted.end())return;
                output.write(reinterpret_cast<const char*>(&k),sizeof(k));
                output.write(reinterpret_cast<const char*>(y),96000);
                output.write(reinterpret_cast<const char*>(u),24000);
                output.write(reinterpret_cast<const char*>(v),24000);
                wanted.erase(it);
                output.flush();
            }
        };
        static Capture worker;
        std::lock_guard lk(db.guard);
        for(unsigned n=0;n<h/240;n++)worker.frame(y.data()+96000*n,u.data()+24000*n,v.data()+24000*n);
        return;
    }
    if(!db.cinema||!db.decoder)return;
    for(unsigned n=0;n<h/240;n++)db.register_frame(n,h/240,y.data()+96000*n,u.data()+24000*n,v.data()+24000*n,rgb.data()+288000*n);
}
bool static_image(uint64_t hash,unsigned w,unsigned h,unsigned fmt){
    // Movie frames can have a different replacement as the decoder advances.
    if(fmt==1 && w==512 && (h==512||h==256))return false;
    const auto& db=library();
    if(!db.enabled)return false;
    // The pack index is immutable for the session. Cache classification,
    // never GPU handles, so eviction and dynamic uploads remain unchanged.
    struct Match { U64 key; unsigned width,height,format; bool found; };
    static thread_local Match hot[256]{};
    auto& slot=hot[hash&255];
    if(slot.key==hash && slot.width==w && slot.height==h && slot.format==fmt)
        return slot.found;
    slot={hash,w,h,fmt,false};
    auto range=db.images.equal_range(hash);
    for(auto it=range.first;it!=range.second;++it){
        const auto& r=it->second.entry;
        if(r.w==w && r.h==h && r.format==fmt){slot.found=true;return true;}
    }
    return false;
}
bool texture(Image& out,uint64_t hash,unsigned w,unsigned h,unsigned fmt,const uint8_t* raw){
    return library().replace(out,hash,w,h,fmt,raw);
}
void stats(){
    auto& db=library();
    if(test()){
        std::scoped_lock lk(db.guard,db.traceLock);
        db.trace.flush();db.seq.flush();db.schedule.flush();
        if(db.transfers.is_open())db.transfers.flush();
        if(db.witness.is_open())db.witness.flush();
        LOG("remaster: signatures_confirmees=%llu",(unsigned long long)db.calibrated.load());
        LOG("remaster: lectures_paralleles=%llu threads=%zu",(unsigned long long)db.scheduled.load(),db.readers.size());
        LOG("prefetch: decoded=%llu requested=%llu ready=%llu failures=%llu",
            (unsigned long long)db.readAhead.load(),(unsigned long long)db.requested.load(),
            (unsigned long long)db.alreadyReady.load(),(unsigned long long)db.missed.load());
    }
    LOG("remaster: texturesHD=%llu yuv=%llu voisins=%llu absents=%llu videosHD=%llu erreurs=%llu",
        (unsigned long long)db.hits.load(),(unsigned long long)db.matched.load(),(unsigned long long)db.estimated.load(),
        (unsigned long long)db.missing.load(),(unsigned long long)db.movies.load(),(unsigned long long)db.failed.load());
}
} // namespace remaster
