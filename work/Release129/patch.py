from pathlib import Path
src=Path('Before/sdl.cpp').read_bytes()
def replace(a,b):
    global src
    assert src.count(a.encode())==1,a
    src=src.replace(a.encode(),b.replace('\n','\r\n').encode())
replace('#include "battle_drag.h"', '#include "battle_drag.h"\n#include "Pacing.h"')
replace('    Uint64 lastPresent=0;', '    frontend::VSyncPacer displayPacer(SDL_GetTicksNS());\n    Uint64 lastPresent=0;')
replace('if(!pacedByDisplay && lastPresent', 'if(!s.vsync && lastPresent')
replace('        }else if(test) SDL_Delay(2);','''        }
        if(s.vsync){
            const auto remaining=displayPacer.afterPresent(SDL_GetTicksNS());
            if(remaining) SDL_DelayPrecise(remaining);
        }
        if(test && !measurePacing) SDL_Delay(2);''')
Path('sdl.cpp').write_bytes(src)
