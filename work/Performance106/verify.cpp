#include "read_cache.h"
#include <iostream>
#include <array>
#include <chrono>
#include <sstream>

namespace platform {
std::filesystem::path data_dir(){return std::filesystem::current_path();}
}
int main(){
    std::ifstream manifest("ReadCache.tsv");
    std::string source, mirror;
    int files=0;
    uint64_t n, t, u;
    while(manifest >> n >> t >> u && manifest.get()=='\t' && std::getline(manifest,source,'\t') && std::getline(manifest,mirror)){
        auto f=platform::open_asset(source,std::ios::binary|std::ios::ate);
        std::ifstream orig(source,std::ios::binary);
        if(!f || !orig || f.tellg()!=std::streampos(n))return 1;
        std::array<char,4096> a{},b{};
        for(auto offset:{uint64_t(0),n/2,n-4096}){
            f.seekg(offset);orig.seekg(offset);
            if(!f.read(a.data(),a.size()) || !orig.read(b.data(),b.size()) || a!=b)return 2;
        }
        ++files;
    }
    std::cout<<files<<" sampled\n";
    return files==18?0:3;
}
