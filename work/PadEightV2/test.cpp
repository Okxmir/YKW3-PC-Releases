#include <cassert>
#include <fstream>
#include <string>
#include "pad_eight.h"
int main(){
    using hd::pad_eight::apply;
    const auto hash=0x45beca816b589dd8ULL;
    for(std::string lang : {"en","fr","de","it","es"}){
        std::vector<uint8_t> v(2048*1024*4);
        std::ifstream in(lang+".bin",std::ios::binary);
        assert(in.read(reinterpret_cast<char*>(v.data()),v.size()));
        auto ref=v;
        assert(!apply(hash+1,256,512,4,4,v));
        assert(!apply(hash,256,512,4,2,v));
        assert(!apply(hash,256,512,0,4,v));
        assert(!apply(hash,512,256,4,4,v));
        assert(ref==v);
        assert(apply(hash,256,512,4,4,v));
        auto after=v;
        assert(apply(hash,256,512,4,4,v) && after==v);
        std::ofstream out(lang+".after",std::ios::binary);
        assert(out.write(reinterpret_cast<char*>(v.data()),v.size()));
    }
}
