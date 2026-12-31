from pathlib import Path
src=Path('../Release132')
rt=Path('../SingleROM/Host/runtime/src')
def edit(source,out,pairs):
 s=source.read_text(encoding="utf-8")
 for k,v in pairs:
  assert s.count(k)==1,(k,s.count(k))
  s=s.replace(k,v)
 Path(out).write_text(s,encoding="utf-8")
edit(rt/'kernel/kernel.cpp','kernel.cpp',[('} // namespace kernel\n\nextern "C"', '} // namespace kernel\n#include "guest.inc"\nextern "C"'),('    RecompFn fn = kernel::lookup(target);','    if(gift::event(ctx,target))return;\n    RecompFn fn = kernel::lookup(target);')])
edit(src/'sdl.cpp','sdl.cpp',[
 ('namespace frontend {','#include "gift.h"\n#include "shop.h"\nnamespace frontend {'),
 ('    return in;\n}\n\nvoid play_audio','    if(gift::panel!=0 || SDL_GetTicks()<gift::quiet.load())return {};\n    return in;\n}\n\nvoid play_audio'),
 ('    const bool test = std::getenv("YKW3_TEST_DATA") != nullptr;','    const bool test = std::getenv("YW2_CONTROL") != nullptr;'),
 ('    for (;;) {\n        SDL_Event e;','    gift::init();\n    for (;;) {\n        SDL_Event e;'),
 ('        const bool pressed=clicked || pointer_down;','''        if(gift::installed){
            const auto kb=SDL_GetKeyboardState(nullptr);
            auto key=[&](SDL_Scancode code){return test?control.fake_key==code:kb[code];};
            uint32_t buttons=in.buttons;
            if(clicked) buttons=0;
            if(test && !clicked){std::lock_guard lk(control.lock);buttons|=control.held.buttons;}
            if(key(SDL_SCANCODE_ESCAPE))buttons|=BTN_B;
            if(key(SDL_SCANCODE_RETURN))buttons|=BTN_A;
            if(key(SDL_SCANCODE_LEFT)||in.circle_x<-90)buttons|=BTN_LEFT;
            if(key(SDL_SCANCODE_RIGHT)||in.circle_x>90)buttons|=BTN_RIGHT;
            if(key(SDL_SCANCODE_UP)||in.circle_y>90)buttons|=BTN_UP;
            if(key(SDL_SCANCODE_DOWN)||in.circle_y<-90)buttons|=BTN_DOWN;
            float ax=0,ay=0;
            SDL_RenderCoordinatesFromWindow(renderer,mx,my,&ax,&ay);
            gift::tick(key(SDL_SCANCODE_F8),unified && !std::strcmp(fusion.mode,"exploration"),clicked,ax*1280/layout.w,ay*720/layout.h,
                (buttons&BTN_A?1:0)|(buttons&BTN_B?2:0)|(buttons&BTN_LEFT?4:0)|(buttons&BTN_RIGHT?8:0)|(buttons&BTN_UP?16:0)|(buttons&BTN_DOWN?32:0)|(buttons&BTN_L?64:0)|(buttons&BTN_R?128:0)|(buttons&BTN_X?256:0));
            if(gift::panel!=0||SDL_GetTicks()<gift::quiet.load())in={};
        }
        const bool pressed=clicked || pointer_down;'''),
 ('        static const char *window_shot =','        gift::paint(renderer,layout.w,layout.h);\n        static const char *window_shot =')])

