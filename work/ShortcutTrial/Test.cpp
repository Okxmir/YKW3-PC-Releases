#include <string>
#include <fstream>
#include <cassert>
#include <cstdio>
#include "trial.h"
using namespace hd::shortcuts;
Bytes readFile(std::string path,int size){
    std::ifstream in(path,std::ios::binary);
    Bytes b(size);
    assert(in.read((char*)b.data(),size));
    assert(in.peek()==EOF);
    return b;
}
int main(){
    std::string languages[]={"fr","en","de","it","es"};
    constexpr int tile=4*side*side;
    Cell locations[]={radar,cells[10],cells[0],cells[8],cells[6]};
    int i=0;
    for(auto lang:languages){
        auto expected=readFile(lang+".expected",5*tile);
        for(int w:{64,256}){
            uint64_t id=w==64?0x9d29518f002ec449ULL:sheets[i];
            assert(matches(id,w,w,w==64?0:13));
            char hex[30];sprintf_s(hex,"%016llx",id);
            auto src=readFile("../ShortcutHD/"+lang+"-"+hex+".rgba",w*w*64);
            auto baseline=src;
            hd::shortcuts::apply(id,w,baseline);
            hd::trial::apply(id,w,src);
            for(int j=w==64?0:1;j<(w==64?1:5);j++){
                auto c=locations[j];
                for(int x=0;x<side;x++)
                    std::copy_n(expected.data()+tile*j+4*x*side,side*4,baseline.data()+4*((c.x*K+x)*w*K+c.y*K));
            }
            if(src!=baseline){fprintf(stderr,"Mismatch %s %d\n",lang.c_str(),w);return 1;}
        }
        printf("%s: 5 sprites and remaining sheet bytes OK\n",lang.c_str());++i;
    }
}
