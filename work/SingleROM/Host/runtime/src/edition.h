#pragma once
#include <cstdint>
#include <string_view>

// The code, save directory, language-specific packs and audio all follow the
// title inside the selected cartridge. Never use a translated filename.
namespace edition {
struct Release {
    uint64_t id;
    const char* code;
    const char* product;
    const char* label;
    unsigned console;
};
inline constexpr Release releases[]={
    {0x00040000001d6800ULL,"en","ALZP","English",1},
    {0x00040000001d6900ULL,"fr","ALZF","Français",2},
    {0x00040000001d6a00ULL,"de","ALZD","Deutsch",3},
    {0x00040000001d6b00ULL,"it","ALZI","Italiano",4},
    {0x00040000001d6c00ULL,"es","ALZS","Español",5}
};
// Set by the frontend before it starts any emulated service or renderer.
inline unsigned selected=0;
inline const Release& current() {return releases[selected];}
inline int number(uint64_t id) {
    for(unsigned i=0;i<5;++i)if(releases[i].id==id)return int(i);
    return -1;
}
} // namespace edition
