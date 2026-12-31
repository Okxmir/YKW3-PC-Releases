from pathlib import Path
src=Path('gpu.cpp').read_text(encoding="utf-8")
def change(a,b):
 global src
 assert src.count(a)==1,(a,src.count(a))
 src=src.replace(a,b)
change('struct Surface {','''// Diagnostic transfer counts, enabled only by the existing FPS trace.
static const bool trackWork=std::getenv("YW2_FPS")!=nullptr;
struct Work {
    uint64_t blitPixels=0, copyBytes=0, resolvePixels=0;
    int frames=0, resolves=0, clears=0;
} saved;
struct Surface {''')
change('    bool interpolated = false;', '''    bool keepSamples=false;
    bool interpolated = false;''')
change('void render_target(SDL_GPUColorTargetInfo& ct,Surface& s,bool mid){','''void render_target(SDL_GPUColorTargetInfo& ct,Surface& s,bool mid,bool keepSamples=false){''')
change('    ct.resolve_texture=coverage?output:nullptr;', '''    if(coverage && keepSamples){
        ct.resolve_texture=nullptr;
        ct.store_op=SDL_GPU_STOREOP_STORE;
        if(trackWork){saved.resolvePixels+=uint64_t(s.tw)*s.th;++saved.resolves;}
        return;
    }
    ct.resolve_texture=coverage?output:nullptr;''')
change('Surface *&bound_depth, Surface *color, Surface *depth) {','Surface *&bound_depth, Surface *color, Surface *depth, bool keepSamples) {')
change('    render_target(ct,*color,false);','    render_target(ct,*color,false,keepSamples);')
change('        begin_render_pass(cmd, pass, bc, bd, d.color, d.depth);','        begin_render_pass(cmd, pass, bc, bd, d.color, d.depth,d.keepSamples);')
change('                render_target(ct,*d.color,true);','                render_target(ct,*d.color,true,d.keepSamples);')
change('void flush() {','''// A depth switch ends a pass but the next pass still reads the same
// multisample attachment. Resolve only on the last pass of a contiguous
// run. Never cross a flush, colour change, or read of the resolved target.
void plan_resolves(){
    for(size_t begin=0;begin<batch.size();){
        auto* s=batch[begin].color;
        size_t end=begin;
        size_t last=begin;
        bool feedback=false;
        while(end<batch.size() && batch[end].color==s){
            const auto& d=batch[end];
            if(end>begin && d.depth!=batch[end-1].depth)last=end;
            feedback|=d.district || d.tex[0]==s->tex || d.tex[1]==s->tex || d.tex[2]==s->tex;
            ++end;
        }
        if(s->samples && s->height==400 && !feedback)
            for(size_t j=begin;j<last;j++)batch[j].keepSamples=true;
        begin=end;
    }
}
void flush() {''')
change('    if (interp_this) sync_twins(cmd, reloaded);','    plan_resolves();\n    if (interp_this) sync_twins(cmd, reloaded);')
change('        if(s->clearTwin){','''        if(s->clearTwin){
            if(trackWork){
                ++saved.clears;
                auto samples=1ull<<unsigned(s->sample_count);
                saved.copyBytes+=uint64_t(s->tw)*s->th*4*(s->depth?samples:(s->samples?samples+1:1));
            }''')
change('    if (queue) blit(src->tex, q.tex[qslot]);','''    if (queue) {
        blit(src->tex, q.tex[qslot]);
        if(trackWork)saved.blitPixels+=uint64_t(w)*h;
    }
    if(top && trackWork && ++saved.frames==150){
        LOG("reuse: frames=150 blit-pixels=%llu copy-bytes=%llu clears=%d resolve-pixels=%llu resolves=%d",
            (unsigned long long)saved.blitPixels,(unsigned long long)saved.copyBytes,saved.clears,
            (unsigned long long)saved.resolvePixels,saved.resolves);
        saved={};
    }''')
Path('gpu.cpp').write_text(src,encoding='utf8')

