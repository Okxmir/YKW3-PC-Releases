    // Chibikumi: the planets on the top LCD and numbered controls on
    // the bottom LCD are shared between editions, unlike the prompts.
    if(!isMovie && (has(t,0xcad1c0ecd26c7839ULL) || has(b,0xaa535302c4c8c1e7ULL))){
        mode="assemblage";
        ramp(whole,{15,24,64,255},{30,65,125,255});
        constexpr Box model{7,55.5f,230,129}, controls{245,54,176,132};
        panel(model,4);
        panel(controls,4);
        quad(top,whole,model);
        item("pieces",lower,controls,false);
        return;
    }
    // Reading a key item leaves the inventory drawn under a LIST veil
    // (not WIN). Only Back is painted above it. Keep the whole illustration
    // on screen and don't let clicks reach disabled inventory slots.
    // The three wallpaper draws arrive before the picture. Apply the same
    // layout during that interval so the bag doesn't flash over the scene.
    const bool waitingForPicture=t.size()==3 && t[0].hash==0x79d3b6425d468782ULL &&
        t[1].hash==0x64ac2d1e42e06dfcULL && t[2].hash==0x3eb38b3bd83c6a3cULL;
    if(!isMovie && std::any_of(b.begin(),b.end(),composition::inventory_tabs) &&
       (waitingForPicture || std::any_of(t.begin(),t.end(),[](const auto& a){
           return !a.perspective && a.format==0 && a.width==256 && a.height==512 &&
                  a.x0<=0 && a.y0<=0 && a.x1>=428 && a.y1>=240;
       }))){
        auto veil=std::find_if(b.begin(),b.end(),[](const auto& a){
            return a.hash==LIST && a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239;
        });
        if(veil!=b.end() && std::any_of(veil+1,b.end(),[](const auto& a){
            return a.hash==CHOICE && a.x0<=1 && a.x1<=71 && a.y0>=201 && a.y1>=239;
        })){
            mode="illustration_objet";
            key("retour",{0,208,64,32},{-8,207,72,38},{5,207,56,29.56f},BTN_B);
            return;
        }
    }
