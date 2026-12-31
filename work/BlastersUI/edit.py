from pathlib import Path
w=Path('work/BlastersUI')
block=(w/'block.cpp').read_text('utf-8-sig')
for folder,src in [('sources/clockwork','local'),('SingleROM/Host','host')]:
 r=Path('work')/folder/'runtime/src'
 data=(w/(src+'.bak')).read_text('utf8')
 marker='    constexpr uint64_t FIGHT='
 assert data.count(marker)==1
 (r/'frontend/fusion.cpp').write_text(data.replace(marker,block+marker),encoding='utf8')
 p=r/'frontend/sdl.cpp'
 data=(w/(src+'sdl.bak')).read_text('utf8').replace('float mx, my, lx, ly;', 'float mx, my, lx=0, ly=0;')
 marker='    Uint64 pointer_seen=0, pointer_last=SDL_GetTicks();'
 assert data.count(marker)==1
 data=data.replace(marker,marker+"""
    bool pointerHeld=false;
    int toolX=-1,toolDeadline=-1,confirmFrom=-1;
    bool toolClick=false;
""")
 marker='        if(test && (control.fake_key!=SDL_SCANCODE_UNKNOWN||control.test_click||control.pad_button>=0||control.pad_axis>=0)){'
 assert data.count(marker)==1
 data=data.replace(marker,"""        // A wheel tap focuses an inactive tool but doesn't launch it.
        // Confirm only a new pointer press on the exact requested icon
        // after the game has drawn its yellow focus ring. Never carry the
        // press into a drill choice, course menu, or the aiming surface.
        const bool pressed=clicked || pointer_down;
        const int frame=top_frames.load(std::memory_order_relaxed);
        const bool wheel=unified && !std::strcmp(fusion.mode,"d_link");
        if(!wheel || frame>toolDeadline || (in.buttons & ~BTN_A))toolX=-1;
        if(!pressed)toolClick=false;
        if(wheel && pressed && !pointerHeld){
            toolX=-1;
            if(in.touching && !in.buttons)for(const auto& z:fusion.targets){
                if(std::strncmp(z.role,"outil_",6) || lx<z.to.x || ly<z.to.y ||
                   lx>=z.to.x+z.to.w || ly>=z.to.y+z.to.h)continue;
                toolX=int(z.from.x); toolDeadline=frame+44;confirmFrom=-1;toolClick=true;
            }
            if(in.buttons==BTN_A)toolClick=true;
        }
        if(toolX>=0 && wheel){
            for(const auto& z:fusion.targets){
                if(z.button!=BTN_A || int(z.from.x)!=toolX || std::strncmp(z.role,"outil_",6))continue;
                // The guest ignores A while a tap is still settling.
                if(confirmFrom<0)confirmFrom=frame+6;
                in.touching=false;
                if(frame>=confirmFrom)in.buttons|=BTN_A;
                else in.buttons&=~BTN_A;
                break;
            }
        }
        if(toolClick && !wheel){
            in.touching=false;
            if(pressed)in.buttons&=~BTN_A;
        }
        pointerHeld=pressed;
"""+marker)
 if p.read_text("utf8")!=data:p.write_text(data,encoding='utf8')
 p=r/'video/gpu/gpu.cpp'
 data=(w/'gpu.bak').read_text('utf8')
 marker='            if(!d.fg_pipeline || d.color->height!=320 || !d.count)continue;'
 assert data.count(marker)==1
 data=data.replace(marker,marker+"""
            // Blasters T emits the signal key immediately after its floor
            // plan and live markers. Preserve this surface before the HUD.
            if(d.layer.hash==0x8667e308ebd3498cULL && std::abs(d.layer.x0-280)<.5f &&
               std::abs(d.layer.y0-154)<.5f && d.layer.x1>319 && std::abs(d.layer.y1-200)<.5f)
                d.district=true;""")
 marker='            if(d.color->height==320 && (a.hash==0x36de8ba0a39c1b3aULL || a.hash==0x73ae1fe39fd41c80ULL ||'
 assert data.count(marker)==1
 data=data.replace(marker,"""            if(d.district && a.hash==0x8667e308ebd3498cULL){
                if(p){SDL_EndGPURenderPass(p);p=nullptr;}
                started=false;
            }
"""+marker)
 if p.read_text("utf8")!=data:p.write_text(data,encoding='utf8')
