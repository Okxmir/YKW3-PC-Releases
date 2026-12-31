"""Produces the atlas lists of places for individual re-adjustments of landmarks."""
from textures import candidates,ROOT,RAW,open_image
from deliver import ecrire
from pathlib import Path
import re
def build():
    gr={'local_labels':set(),'world_labels':set(),'world_tiles':set(),'world_marks':set(),'event_ribbons':set(),'tutorials':set(),'portraits':set()}
    for k,r in candidates().items():
        name=r['name']
        if '/menu/bustup/' in name:gr['portraits'].add(k[0])
        if '/menu/help/en/hlp_' in name and (r['w'],r['h'])==(512,256):gr['tutorials'].add(k[0])
        if '/ev_pic/en/cap_ev' in name and r['w']>=128:
            with RAW.open('rb') as binary:
                im=open_image(binary,r)
                blue=sum(b>r+55 and a>100 for r,g,b,a in list(im.crop((0,0,1,im.height)).getdata()))
                if blue>4:gr['event_ribbons'].add(k[0])
        if re.search(r'data/menu/mmname/en/.+[.]xi$',name):gr['local_labels'].add(k[0])
        if re.search(r'data/menu/mm_wmap\d+_en(?:_[fc])?[.]xa/\d+[.]xi$',name) and r['w']<=256:gr['world_labels'].add(k[0])
        m=re.search(r'data/menu/mm_wmap\d+[.]xa/00(\d)[.]xi$',name)
        if m:gr['world_tiles' if m[1]=='0' else 'world_marks'].add(k[0])
    out=['#pragma once','#include <cstdint>','#include <algorithm>','namespace map_atlas {']
    for group,keys in gr.items():
        if not keys:raise ValueError(group)
        if len(keys)>256:
            out+=['inline bool '+group+'(uint64_t id) {','    static constexpr uint64_t ids[]={']
            out+=['        0x%016xULL,'%code for code in sorted(keys)]
            out+=['    };','    return std::binary_search(ids,ids+sizeof(ids)/sizeof(ids[0]),id);','}']
            continue
        out+=['inline bool '+group+'(uint64_t id) {','    switch(id) {']
        out+=['    case 0x%016xULL:'%code for code in sorted(keys)]
        out+=['        return true;','    default: return false;','    }','}']
    out+=['} // namespace map_atlas','']
    print({k:len(v) for k,v in gr.items()})
    ecrire(ROOT/'work/sources/clockwork/runtime/src/video/map_atlas.h','\n'.join(out))
if __name__=='__main__':build()
