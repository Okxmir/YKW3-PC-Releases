from pathlib import Path
p=Path('prepn.py').read_text()
p=p[:p.index('        static bool was=false;')]+'''        static uint64_t nextCheck=0;
        auto nowMs=SDL_GetTicks();
        if(nowMs>=nextCheck){gift::persist();nextCheck=nowMs+150;}
'''+p[p.index('        const bool pressed=clicked || pointer_down;"""'):]
p=p.replace('kn.cpp','k5.cpp').replace('sn.cpp','s5.cpp').replace('native_test.inc','desk.inc').replace('native.h','desk.h')
exec(p)
p=Path('native_test.inc').read_text().replace('native.h','desk.h').replace(' if(cmd==500)return ready && shortcut.exchange(false);',' if(cmd>=0x1000000 && cmd<0x2000000){ icons.store(cmd&0xffffff);return 1;}').replace('active=false;showing=false','icons=0;active=false;showing=false').replace('if(!data||!std::getenv("YKW3_BANQUE_FR"))return;', 'const char* title=std::getenv("YKW3_GIFT_TITLE");if(!data||!title)return;').replace('fs::path(data)/"games/00040000001d6900/save/game1.yw"','fs::path(data)/"games"/title/"save/game1.yw"').replace('liste du jeu, FR','liste du jeu, %s",title); //').replace('static bool changed=false,ready=false,active=false;', 'static bool changed=false,active=false;static std::atomic_bool ready=false;').replace('active=ready;', 'active=ready.load();')
p=p.replace('",title); //");','",title);')
Path('desk.inc').write_text(p)
Path('desk.h').write_text('#pragma once\n#include "gift.h"\nnamespace gift {inline std::atomic_uint icons{0};inline std::atomic_bool showing{false};void init();void persist();}\n')
p=Path('fn.cpp').read_text(encoding="utf8").replace('native.h','desk.h')
p=p.replace('const float h=s.h-1;', 'const float rh=s.h-1;').replace('s.y+.5f,284,h};','s.y+.5f,284,rh};')
line='item("reponse",row,{cx-.5f*row.w*k,topY+(row.y-s.y)*k,row.w*k,row.h*k},true,8);'
assert line in p
p=p.replace(line,'''Box dst{cx-.5f*row.w*k,topY+(row.y-s.y)*k,row.w*k,row.h*k};
                    item("reponse",row,dst,true,8);
                    auto slot=&s-answers.data();
                    auto id=slot<3 ? ((gift::icons.load()>>(8*slot))&255U) : 0U;
                    if(id && id<=175){
                        static SDL_Texture* atlas=nullptr;
                        static bool tried=false;
                        if(!tried){
                            tried=true;
                            std::ifstream input("sprites.rgba",std::ios::binary);
                            std::vector<unsigned char> data(32*32*175*4);
                            if(input.read(reinterpret_cast<char*>(data.data()),data.size())){
                                atlas=SDL_CreateTexture(r,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,32*7,32*25);
                                if(atlas){
                                    SDL_UpdateTexture(atlas,nullptr,data.data(),32*7*4);
                                    SDL_SetTextureBlendMode(atlas,SDL_BLENDMODE_BLEND);
                                    SDL_SetTextureScaleMode(atlas,SDL_SCALEMODE_LINEAR);
                                }
                            }
                        }
                        if(atlas){
                            const float dim=27*k;
                            SDL_FRect src{float(((id-1)%7)*32)+.5f,float(((id-1)/7)*32)+.5f,31,31};
                            SDL_FRect targetIcon{dst.x+12*k,dst.y+(dst.h-dim)*.5f-2*k,dim,dim};
                            SDL_RenderTexture(r,atlas,&src,&targetIcon);
                        }
                    }''')
Path('f5.cpp').write_text(p,encoding='utf8')

