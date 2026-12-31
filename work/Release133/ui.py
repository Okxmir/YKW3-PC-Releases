from pathlib import Path
p=Path('fusion.cpp')
s=Path('../BankTest/f5.cpp').read_text(encoding="utf8")
a=s.index('                    // Ignore the edge of the exploration HUD')
b=s.index('                    auto id=slot',a)
s=s[:a]+'''                    // Native focus adds two pixels to a row. Anchor the list to
                    // the label centres, independently of focus and of the red footer.
                    const int slot=int(&s-answers.data());
                    const float scale=std::min(expanded?.927f:.82f,199.f/(47.f*answers.size()));
                    const float y=s.y+s.h-43.f;
                    Box row{19,y,284,42};
                    float dy=(slot-.5f*(answers.size()-1))*47.f-21.f;
                    Box dst{214.f-142.f*scale,120.f+dy*scale,284*scale,42*scale};
                    item("reponse",row,dst,true,8);
'''+s[b:]
a=s.index('                            std::ifstream input("sprites.rgba"')
b=s.index('                        if(atlas){\n                            const float dim',a)
s=s[:a]+'''                            atlas=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,32*7,32*25);
                            if(atlas){
                                SDL_UpdateTexture(atlas,nullptr,gift::atlas,32*7*4);
                                SDL_SetTextureBlendMode(atlas,SDL_BLENDMODE_BLEND);
                                SDL_SetTextureScaleMode(atlas,SDL_SCALEMODE_LINEAR);
                            }
                        }
'''+s[b:]
s=s.replace('dim=27*k','dim=27*scale').replace('dst.x+12*k,dst.y+(dst.h-dim)*.5f-2*k','dst.x+12*scale,dst.y+(dst.h-dim)*.5f-2*scale')
p.write_text(s,encoding='utf8')
p=Path('gpu.cpp')
s=Path('../Release132/gpu.cpp').read_text(encoding='utf8')
i=s.index('        }else if(cur.color->height==400 && composition::active()',s.index('void end_draw()'))
s=s[:i]+'''            // The fifth selected answer uses an offset highlight, while
            // the caption and native input stay on the original baseline.
            if(cur.color->height==320 && gift::showing && cur.viewport.w>0 &&
               ((a.hash==0x36de8ba0a39c1b3aULL && a.count==42 && a.x0>19 && a.x0<21 && a.y1>234 && a.y1<236) ||
                (a.hash==0xbd7d5af9df9c9369ULL && a.x0>22 && a.x0<24 && a.y0>195 && a.y0<197))){
                const float shift=22.f*tw*s/(240.f*cur.viewport.w);
                for(uint32_t i=cur.first;i<cur.first+cur.count;++i)
                    vertices[i].pos[0]+=shift;
                a.y0-=11; a.y1-=11;
            }
'''+s[i:]
p.write_text('#include "desk.h"\n'+s,encoding='utf8')
p=Path('sdl.cpp')
s=Path('../Release132/sdl.cpp').read_text(encoding='utf8').replace('constexpr int DEADZONE = 6000;', 'const int DEADZONE = gift::showing ? 12000 : 6000;')
p.write_text('#include "desk.h"\n'+s,encoding='utf8')


