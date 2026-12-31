from pathlib import Path
import shutil
for root in [Path('work/SingleROM/Host/runtime/src'),Path('work/sources/clockwork/runtime/src')]:
 def patch(file,a,b):
    f=root/file
    raw=f.read_bytes()
    s=raw.decode()
    if '\r\n' in s:
        a=a.replace('\n','\r\n')
        b=b.replace('\n','\r\n')
    assert s.count(a)==1,(f,a)
    f.write_bytes(s.replace(a,b).encode())
 shutil.copyfile('work/BattlePad/battle_pad.h',root/'frontend/battle_pad.h')
 patch('frontend/sdl.cpp','#include "battle_drag.h"','#include "battle_drag.h"\n#include "battle_pad.h"')
 patch('frontend/sdl.cpp','bool horizontal_answers=false;', 'bool horizontal_answers=false;\nBattlePad battlePad;')
 patch('frontend/sdl.cpp','    if(horizontal_answers){','    battlePad.apply(in,top_frames.load(std::memory_order_relaxed));\n    if(horizontal_answers){')
 patch('frontend/sdl.cpp','            current_input = in;', '''            current_input = in;
            battlePad.focus=unified && !std::strcmp(fusion.mode,"combat") && !pressed
                ? fusion.battleFocus : BattlePad::off;''')
 patch('frontend/fusion.h','    bool canAim=false;','    int battleFocus=-1;\n    bool canAim=false;')
 patch('video/composition.h','    bool zombieDial=false;\n};','''    bool zombieDial=false;
};
// The animated 34x26 hand shares an atlas with the rings around medals.
// Its left edge oscillates by 6 px. The first formation cell starts at 55.
inline int battle_cursor(const Layer& a) {
    if(a.hash!=0x4e9327c68a97824bULL || a.count!=6 || a.perspective ||
       a.x1-a.x0<33 || a.x1-a.x0>35 || a.y1-a.y0<25 || a.y1-a.y0>27)return -1;
    const bool left=a.x0>=39 && a.x0<=51, right=a.x0>=235 && a.x0<=247;
    if(left || right){
        if(a.y0>=34 && a.y0<=36)return right?1:0;
        if(a.y0>=146 && a.y0<=148)return right?3:2;
    }
    return 4;
}''')
 patch('frontend/fusion.cpp','            // Rotate the four live slanted labels to horizontal.', '''            battleFocus=-1;
            if(!select)for(auto& layer:b){
                const int cursor=composition::battle_cursor(layer);
                if(cursor>=0)battleFocus=cursor;
            }
            int actionIndex=0;
            // Rotate the four live slanted labels to horizontal.''')
 patch('frontend/fusion.cpp','                rect(grow(d,1.7f),navy,11);\n                rect(grow(d,.86f),cream,10.36f);','''                const bool focused=battleFocus==actionIndex++;
                rect(grow(d,focused?3.2f:1.7f),navy,focused?13.f:11.f);
                if(focused)rect(grow(d,2.4f),{255,218,25,255},12.1f);
                rect(grow(d,.86f),cream,10.36f);''')
 patch('video/gpu/gpu.cpp','            arrange_map_controls(d,page,local);','''            // The PC action ring replaces the hand at the native side buttons.
            // Keep the hand on the grid, the bench and the selection dialogs.
            if(page==Page::Battle){
                const int slot=composition::battle_cursor(d.layer);
                if(slot>=0 && slot<4 && std::any_of(batch.begin(),batch.end(),[](const auto& draw){
                    const auto& a=draw.layer;
                    return draw.color->height==320 && a.hash==0xe0a19bcd9134d166ULL &&
                           a.x0<1 && a.x1>=73 && a.x1<85 && a.y1>99 && a.y1<110;
                }) && std::none_of(batch.begin(),batch.end(),[](const auto& draw){
                    return draw.layer.hash==0x6122bdaaa5aa67e4ULL;
                })){
                    move_rect(d,d.first,d.count,1,1,-400.f,0.f);
                    continue;
                }
            }
            arrange_map_controls(d,page,local);''')
