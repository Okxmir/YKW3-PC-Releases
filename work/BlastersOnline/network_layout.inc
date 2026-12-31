    // Keep the native explanation and the network menu visible independently.
    // Both apps own this title sprite. Background textures change with the
    // player's Pad theme, including while a network dialog is open.
    static const bool onlineTest=std::getenv("YKW3_SUPABASE")!=nullptr;
    if(onlineTest && !isMovie && !expanded && std::any_of(b.begin(),b.end(),[](const auto& layer){
        return isPadNetworkAtlas(layer.hash) &&
               std::lround(layer.x0)==0 && std::lround(layer.y0)==0;
    })){
        mode="online_menu";
        ramp(whole,{27,20,60,255},{30,73,98,255});
        constexpr Box details{7,65,194,109}, controls{209,40.5f,212,159};
        panel(details,4);
        panel(controls,4);
        quad(top,whole,details,false,4);
        item("network",lower,controls,false,4);
        return;
    }
