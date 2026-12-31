from pathlib import Path
src=Path('../Release133/gpu.cpp').read_text(encoding="utf-8")
def change(a,b):
 global src
 assert src.count(a)==1,(a,src.count(a))
 src=src.replace(a,b)
change('    uint64_t twin_frame = UINT64_MAX;', '''    uint64_t twin_frame = UINT64_MAX;
    // Exact contents after a full clear, valid only until the next write.
    bool solid=false, clearTwin=false;
    SDL_FColor clearColor{};
    float clearDepth=1;
    uint8_t clearStencil=0;''')
change('    s->reload = false;\n    if (s->depth)', '    s->reload = false;\n    s->solid=false;\n    if (s->depth)')
change('    for (Surface *s : depth_clears) {','''    for (Surface *s : depth_clears) {
        s->solid=true;s->clearDepth=1;s->clearStencil=0;''')
change('            dt.clear_stencil = s->format == 3 ? uint8_t(value >> 24) : 0;', '''            dt.clear_stencil = s->format == 3 ? uint8_t(value >> 24) : 0;
            s->solid=true;s->clearDepth=dt.clear_depth;s->clearStencil=dt.clear_stencil;''')
change('            ct.clear_color = {c.r / 255.0f, c.g / 255.0f, c.b / 255.0f, c.a / 255.0f};','''            ct.clear_color = {c.r / 255.0f, c.g / 255.0f, c.b / 255.0f, c.a / 255.0f};
            s->solid=true;s->clearColor=ct.clear_color;''')
change('down->drawn=true;','down->solid=false;down->drawn=true;')
change('    dst->drawn=true;', '    dst->solid=false;dst->drawn=true;')
change('        d.color->drawn = true;', '''        d.color->drawn = true;
        d.color->solid=false;
        if(d.depth)d.depth->solid=false;''')
change('    SDL_GPUCopyPass *pass = SDL_BeginGPUCopyPass(cmd);\n    for (Surface *s : copy) {','''    SDL_GPUCopyPass *pass=nullptr;
    for (Surface *s : copy) {''')
change('''        SDL_GPUTextureLocation from{}, to{};
        from.texture = s->tex, to.texture = s->twin;
        SDL_CopyGPUTextureToTexture(pass, &from, &to, s->tw, s->th, 1, false);
        if (s->samples) {
            if (!s->twin_samples)s->twin_samples=make_texture(s->tw,s->th,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                                            SDL_GPU_TEXTUREUSAGE_COLOR_TARGET,s->sample_count);''','''        if (s->samples && !s->twin_samples)
            s->twin_samples=make_texture(s->tw,s->th,SDL_GPU_TEXTUREFORMAT_R8G8B8A8_UNORM,
                                         SDL_GPU_TEXTUREUSAGE_COLOR_TARGET,s->sample_count);
        // Initialising on first attachment use avoids copying the full MSAA
        // image, including depth/stencil. Preserve real copies for feedback,
        // reloaded textures, and any surface sampled before its first draw.
        s->clearTwin=false;
        if(s->solid && !s->reload){
            for(const auto& d:batch){
                if(!d.interpolated)continue;
                if(d.tex[0]==s->tex || d.tex[1]==s->tex || d.tex[2]==s->tex)break;
                if(d.color==s || d.depth==s){s->clearTwin=true;break;}
            }
        }
        if(s->clearTwin){
            s->twin_frame=frame_serial;
            continue;
        }
        if(!pass)pass=SDL_BeginGPUCopyPass(cmd);
        SDL_GPUTextureLocation from{}, to{};
        from.texture = s->tex, to.texture = s->twin;
        SDL_CopyGPUTextureToTexture(pass, &from, &to, s->tw, s->th, 1, false);
        if (s->samples) {''')
change('    SDL_EndGPUCopyPass(pass);\n}\n\nvoid release_twins()', '    if(pass)SDL_EndGPUCopyPass(pass);\n}\n\nvoid release_twins()')
change('                pass = SDL_BeginGPURenderPass(cmd, &ct, 1, depth ? &dt : nullptr);','''                if(d.color->clearTwin){
                    ct.load_op=SDL_GPU_LOADOP_CLEAR;
                    ct.clear_color=d.color->clearColor;
                    d.color->clearTwin=false;
                }
                if(depth && d.depth->clearTwin){
                    dt.load_op=dt.stencil_load_op=SDL_GPU_LOADOP_CLEAR;
                    dt.clear_depth=d.depth->clearDepth;
                    dt.clear_stencil=d.depth->clearStencil;
                    d.depth->clearTwin=false;
                }
                pass = SDL_BeginGPURenderPass(cmd, &ct, 1, depth ? &dt : nullptr);''')
change('struct LcdFrames {','''struct LcdFrames {
    // When interpolation is active, the queue owns the latest LCD image.
    // The fallback reader can use it directly until that slot is reused.
    SDL_GPUTexture *queued=nullptr;
    SDL_GPUTexture *current()const{return queued?queued:tex[latest];}''')
change('    LcdFrames &f = lcd[out];','''    LcdFrames &f = lcd[out];
    // Under lcd_lock. Keep an older framebuffer alive by exchanging ownership
    // with an unused texture of the same size, without a GPU copy.
    auto detach=[](SDL_GPUTexture*& texture){
        if(!texture)return;
        for(auto& entry:lcd){
            auto& fb=entry.second;
            if(fb.queued!=texture)continue;
            if(fb.latest>=0)std::swap(texture,fb.tex[fb.latest]);
            fb.queued=nullptr;
            break;
        }
    };''')
change('        for (auto *t : f.tex)','        f.queued=nullptr;\n        for (auto *t : f.tex)')
change('''            for (auto *t : q.tex)
                if (t) retired_lcd.push_back(t);''','''            for (auto *&t : q.tex)if(t){
                detach(t);
                retired_lcd.push_back(t);
            }''')
change('        qslot = q.next, q.next = (q.next + 1) % 8;', '''        qslot = q.next, q.next = (q.next + 1) % 8;
        if(mid)detach(q.tex[qmid]);
        detach(q.tex[qslot]);''')
change('    blit(src->tex, f.tex[slot]);','    if (!queue) blit(src->tex, f.tex[slot]);')
change('    f.latest = slot;', '    f.queued=queue?q.tex[qslot]:nullptr;\n    f.latest = slot;')
assert src.count('it->second.tex[it->second.latest]')==2
src=src.replace('it->second.tex[it->second.latest]','it->second.current()')
Path('gpu.cpp').write_text(src,encoding='utf-8')

