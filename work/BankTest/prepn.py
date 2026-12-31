from pathlib import Path
src=Path('../Release132')
rt=Path('../SingleROM/Host/runtime/src')
def edit(source,out,pairs):
 s=source.read_text(encoding="utf-8")
 for k,v in pairs:
  assert s.count(k)==1,(k,s.count(k))
  s=s.replace(k,v)
 Path(out).write_text(s,encoding="utf-8")
g=Path('guest.inc').read_text();Path('inventory.inc').write_text(g[g.index('static uint32_t call'):g.index('static bool event')])
edit(rt/'kernel/kernel.cpp','kn.cpp',[('} // namespace kernel\n\nextern "C"', '} // namespace kernel\n#include "native_test.inc"\nextern "C"'),('    RecompFn fn = kernel::lookup(target);','    if(gift::event(ctx,target))return;\n    RecompFn fn = kernel::lookup(target);')])
edit(src/'sdl.cpp','sn.cpp',[
 ('namespace frontend {','#include "native.h"\nnamespace frontend {'),
 ('    const bool test = std::getenv("YKW3_TEST_DATA") != nullptr;','    const bool test = std::getenv("YW2_CONTROL") != nullptr;'),
 ('    for (;;) {\n        SDL_Event e;','    gift::init();\n    for (;;) {\n        SDL_Event e;'),
 ('        const bool pressed=clicked || pointer_down;',"""        static bool was=false;
        static uint64_t deadline=0,nextCheck=0;
        bool f8=test ? control.fake_key==SDL_SCANCODE_F8 : SDL_GetKeyboardState(nullptr)[SDL_SCANCODE_F8];
        auto nowMs=SDL_GetTicks();
        if(nowMs>=nextCheck){gift::persist();nextCheck=nowMs+150;}
        if(f8&&!was&&unified&&!std::strcmp(fusion.mode,"exploration")){
            gift::shortcut=true;deadline=nowMs+1100;
        }
        was=f8;
        if(gift::shortcut && nowMs>=deadline)gift::shortcut=false;
        if(gift::shortcut && nowMs+920>deadline)in.buttons|=BTN_X;
        const bool pressed=clicked || pointer_down;""")])
