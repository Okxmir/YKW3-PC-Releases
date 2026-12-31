    // D-Link is a modal wheel drawn over the still active street map.
    // The full-screen MAP draw clears the replay, so only use the wheel
    // and its own guide here. Leave the actual selection to the game.
    if(has(b,MAP) && has(b,0x2f30054b9e2b35dcULL) &&
       std::any_of(b.begin(),b.end(),[](const auto& a){
           return a.hash==MAP && a.y0>25 && a.y1<185 && a.x0>60 && a.x1<260 && a.count==36;
       })){
        mode="d_link";
        const Box src{66,24,188,168},dst{294,60,130.66f,116.76f};
        if(fg){
            rect({307,67,104,104},{16,15,38,127},52);
            quad(fg,src,dst,true);
        }else{
            panel(dst,9);quad(bottom,src,dst,false,9);
        }
        // Keep the original three-way geometry and focus ring even for
        // tools not yet unlocked. Pressing A still runs the focused tool.
        target("outils",src,dst);
        for(const auto& a:b){
            if(a.hash!=MAP || a.count!=36 || a.x0<62 || a.x1>258 || a.y0<25 || a.y1>185)continue;
            const float x=a.x0+24,y=a.y0+24;
            const bool focus=std::any_of(b.begin(),b.end(),[&](const auto& ring){
                return ring.hash==0x03fae270988e21b2ULL && ring.x0<x && ring.x1>x && ring.y0<y && ring.y1>y;
            });
            target(x<135?"outil_gauche":x>185?"outil_droit":"outil_haut",
                   {x-2,y-2,4,4},{dst.x+(x-66)*.695f-19,dst.y+(y-24)*.695f-19,38,38},focus?BTN_A:0);
        }
        key("retour",{0,208,64,32},{-8,207,72,38},{327,169,56,29.56f},BTN_B);
        return;
    }
    // Blasters T uses a common two-part skin, even in the equipment,
    // preparation, shop and storage submenus. Test the skin before more
    // generic inventory and confirmation rules: they reuse numerous tiles.
    const bool camp=has(b,0x25d1b7ae3ce79e90ULL) && has(b,0x9324a910b53f7fc5ULL);
    const bool order=has(b,0x24376419d4a5ec31ULL);
    const bool skin=has(b,0xff5c875bd08dfb5aULL) || has(b,0x155fb6f91bdc88c5ULL) ||
        (has(t,0x284a6e9205d324b2ULL) && has(b,0xadcdb6228bef46c2ULL));
    const bool drill=has(b,0x14a37ca8b8844478ULL);
    const bool cleaner=has(b,0x578fba1b7d7d2aabULL);
    const bool results=has(b,0xbe5a2c79c47ed8ccULL) && has(b,0x1fe82c4bd07539afULL);
    const bool raid=has(b,0x8667e308ebd3498cULL) && !skin;
    const bool blasterPage=drill || cleaner || skin || order || has(b,0xcc9dba14067279aeULL) ||
        has(b,0x4460326a4586de89ULL) || has(b,0xbc4cc9f1076e05c6ULL) ||
        has(b,0x02d736442e8f9568ULL) || results; // The star background alone also appears after regular battles.
    if((camp || raid || blasterPage) && !isMovie){
        if(dialog && !info && !answer_count){
            mode="blasters_dialogue";
            target("lire",lower,whole,BTN_A);
            return;
        }
        if(camp && !skin && !info && !dimmed){
            mode="blasters_camp";
            // Keep the character, GO marker and scrolling objective unobstructed.
            // Each row is a complete localized strip including gear and stats.
            constexpr Box roster{300,94,121.6f,76};
            panel(roster,4);
            quad(bottom,{0,0,320,200},roster,false,4);
            for(int i=0;i<4;i++)
                target("membre",{0,50.f*i,320,50},{300,94+19.f*i,121.6f,19});
            const Box play{311,174,99,19};
            if(fg)quad(fg,{63,207,200,38},play,true,9.5f);
            else quad(bottom,{64,208,198,32},play,false,9);
            target("cooperation",{67,209,187,30},play);
            return;
        }
        if(camp && !skin && dimmed && !info && !answer_count && !has(b,LIST)){
            mode="blasters_attente";
            if(has(t,INFO))target("lire",lower,whole,BTN_A);
            return;
        }
        if(raid && dimmed && !info && !answer_count && !has(b,LIST) &&
           std::none_of(b.begin(),b.end(),[&](const auto& a){return a.hash==WIN && !fullTint(a);})){
            mode="blasters_fin";return;
        }
        if(raid && !dimmed && !info && !has(b,WIN) && !has(b,LIST)){
            mode="blasters_raid";
            // The map copy includes the live marker and the floor name,
            // but precedes the Soultimate, sign and team controls.
            constexpr Box map{318,55,104,65};
            panel(map,4);
            if(district)quad(district,{0,0,320,200},map,true,4);
            else quad(bottom,{0,0,320,200},map,false,4);
            target("plan_donjon",{0,0,320,200},map);
            auto face=[&](const char* role,Box hit,Box art,Box dst){
                const bool round=art.w>47.f;
                const float radius=round?dst.h*.49f:0.f;
                if(round){
                    rect(grow(dst,1.05f),{25,24,44,240},radius+1);
                    rect(grow(dst,.45f),{248,223,160,250},radius+.45f);
                    rect(dst,{43,33,62,255},radius);
                }
                if(fg)quad(fg,art,dst,true,radius);
                else quad(bottom,hit,dst,false,dst.h*.45f);
                target(role,hit,dst);
            };
            // Draw only the allies actually submitted in this party. Keep the
            // physical touch centre fixed even after the leader changes.
            constexpr const char* allies[]={"relais_1","relais_2","relais_3"};
            for(int i=0;i<3;i++){
                const float x=116.f+48*i;
                if(!std::any_of(b.begin(),b.end(),[&](const auto& a){
                    return a.hash==0xc3ba9f54f78621d0ULL && std::abs(a.x0-x)<1 && a.y0>=201 && a.y0<=207;
                }))continue;
                const Box dst{165.f+36*i,203,32,32};
                face(allies[i],{x+6,209,28,28},{x-1,203,45,45},dst);
            }
            if(fg){
                rect({127,217,36,14},{27,22,45,211},7);
                quad(fg,{62,224,53,16},{128,219,34,10.25f},true);
            }
            face("sac",{275,203,44,36},{271,199,54,54},{280,198,37,37});
            face("signal",{281,155,38,40},{279,153,48,48},{96,203,29,29});
            face("ame",{261,1,58,51},{255,-6,68,68},{272,59,38,38});
            return;
        }
        // Use the entire live touch surface for complex subpages, including
        // drag & drop, nested choices, settings, and end-of-raid reports.
        // Never reconstruct a full dialog by stacking transparent glyphs.
        const bool prompt=info && dimmed && std::count_if(b.begin(),b.end(),[](const auto& a){
            return a.hash==WIN && a.y0>=158 && a.y0<=161 && a.y1>203 &&
                (std::abs(a.x0-49)<1 || std::abs(a.x0-177)<1);
        })==2;
        const auto notice=std::find_if(b.begin(),b.end(),[](const auto& a){
            return a.hash==INFO && a.x0<=0 && a.x1>=320 && a.y0>30 && a.y1<199;
        });
        const bool campBag=skin && dimmed && !prompt && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xc3ba9f54f78621d0ULL && a.x0>174 && a.x0<177 && a.y0>23 && a.y0<27;
        });
        const bool banner=!dimmed && ((skin && has(b,0x155fb6f91bdc88c5ULL)) || drill || cleaner);
        const bool device=drill || cleaner;
        const bool footer=(banner || campBag) && has(b,0x6122bdaaa5aa67e4ULL) && has(b,0x0f375d75c302b02dULL);
        const bool hint=footer && order && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==CHOICE && a.y0>=176 && a.y0<=180 && a.x0<1 && a.x1>=319;
        });
        const bool pack=raid && std::any_of(b.begin(),b.end(),[](auto& a){
            return a.hash==0xc3ba9f54f78621d0ULL && a.x0>174 && a.x0<177 && a.y0>23 && a.y0<27;
        });
        const bool pausedRaid=raid && !prompt && !pack && std::any_of(b.begin(),b.end(),[](const auto& a){
            return a.hash==WIN && a.x0>=8 && a.x0<11 && a.y0>185 && a.y1>234;
        });
        mode=campBag?"blasters_stock":drill?"d_link_foreuse":cleaner?"d_link_aspirateur":prompt?"blasters_confirmation":raid?(pack?"blasters_sac":has(b,LIST)?"blasters_reglages":"blasters_pause"):
            order?(hint?"blasters_depart":"blasters_donjons"):has(b,0xd1addca40d674f1cULL)||has(t,0xd1addca40d674f1cULL)?
            "blasters_coffre":has(b,0xcc9dba14067279aeULL)?"blasters_equipe":"blasters_menu";
        if(!raid && dimmed && notice!=b.end() && !prompt && !answer_count && !pausedRaid && !pack && !campBag){
            mode="blasters_message";
            const float topY=notice->y0, height=std::min(240.f-topY,notice->y1-topY+5);
            ramp(whole,{129,72,49,255},{55,32,65,255});
            panel({7,60,214,120});quad(top,whole,{7,60,214,120},false,5);
            const Box box{229,120-height*.3f,192,height*.6f};
            panel(box);quad(bottom,{0,topY,320,height},box,false,5);
            target("lire",lower,whole,BTN_A);
            return;
        }
        if(results && prompt){
            mode="blasters_sauvegarde";
            ramp(whole,{129,72,49,255},{55,32,65,255});
            panel({86,54,256,86.4f});
            quad(bottom,{0,48,320,108},{86,54,256,86.4f},false,5);
            for(float x:{48.f,176.f}){
                const Box dst{86+x*.8f,148,80,40};
                if(fg)quad(fg,{x,158,100,50},dst,true);
                else quad(bottom,{x,158,100,50},dst,false,6);
                target("sauvegarder",{x+6,163,86,35},dst);
            }
            return;
        }
        const SDL_Color dark{45,27,42,255},gold{255,192,60,255};
        ramp(whole,(raid || device)?SDL_Color{38,107,142,255}:SDL_Color{127,71,61,255},
                   (raid || device)?SDL_Color{29,44,85,255}:SDL_Color{63,34,72,255});
        std::vector<SDL_Vertex> field;
        field.reserve(20*32*6);
        for(int j=0;j<20;j++){
            for(int i=0;i<32;i++){
                const float cx=14.f*i+(j%2)*7.f,cy=14.f*j;
                SDL_FColor shade{1.f,.82f,.42f,.06f};
                SDL_Vertex pattern[4]={{{cx,cy-3},shade,{}},{{cx+3,cy},shade,{}},
                    {{cx,cy+3},shade,{}},{{cx-3,cy},shade,{}}};
                const int tris[]={0,1,2,0,2,3};
                for(int k:tris)field.push_back(pattern[k]);
            }
        }
        SDL_RenderGeometry(r,nullptr,field.data(),int(field.size()),nullptr,0);
        if(banner){
            rect({0,0,428,24},dark);
            // Expand a neutral column between the title and counter.
            // Neither the right-hand level nor the left title is scaled.
            constexpr float seam=168;
            quad(bottom,{0,0,seam,24},{0,0,seam,24});
            quad(bottom,{seam,0,1,24},{seam,0,108,24});
            quad(bottom,{seam,0,320-seam,24},{seam+108,0,320-seam,24});
            rect({0,24,428,1.1f},gold);
            target("entete",{0,0,seam,24},{0,0,seam,24});
            target("entete",{seam,0,320-seam,24},{seam+108,0,320-seam,24});
        }
        auto pane=[&](Box box){
            rect(grow(box,2.1f),dark,6);
            rect(grow(box,1.35f),gold,5.25f);
            rect(grow(box,.7f),cream,4.7f);
        };
        const float middle=footer?(hint?103.f:113.f):banner?132.f:120.f;
        const Box detail{7,middle-60,214,120};
        pane(detail);quad(top,whole,detail,false,4);
        const float y=prompt?48.f:banner?24.f:0.f,end=prompt?157.f:pausedRaid?185.f:hint?178.f:footer?207.f:240.f;
        const Box view{229,(prompt?106.f:pausedRaid?101.f:middle)-(end-y)*.3f,192,(end-y)*.6f};
        pane(view);
        item("commandes",{0,y,320,end-y},view,false,4);
        if(pausedRaid){
            for(const auto& a:b){
                if(a.hash!=WIN || a.y0<186 || a.y0>190 || a.y1<235 || a.x1-a.x0<95)continue;
                const Box dst{229+a.x0*.6f,163,59,30};
                item("pause_action",{a.x0,186,98,50},dst,true,6);
            }
        }
        if(prompt){
            // Preserve the question, but lift the two actual options out
            // of the dimmed lower menu. No old commands can receive input.
            if(fg){

                for(float x:{48.f,176.f}){
                    const Box dst{229+x*.6f,146,60,30};
                    quad(fg,{x,158,100,50},dst,true);
                    target("reponse",{x+6,163,86,35},dst);
                }
            }else{
                item("reponses",{0,157,320,51},{229,142,192,30.6f},false,3);
            }
        }
        if(hint){
            const Box tip{60,173,308,23};
            rect(grow(tip,1),dark,12.5f);
            rect(tip,cream,11.5f);
            if(fg)quad(fg,{0,181,320,24},tip,true,11.5f);
            else quad(bottom,{0,181,320,24},tip,false,11.5f);
        }
        if(footer){
            rect({0,202,428,38},{32,17,43,127});
            rect({0,202,428,.65f},{245,171,83,214});
            corners(true);
        }
        return;
    }

