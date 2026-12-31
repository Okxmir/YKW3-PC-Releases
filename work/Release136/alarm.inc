    // The timer_d00 sheet contains both the dial background and its
    // animated hands. Keep the whole LCD and its touch coordinates together.
    const bool alarmClock=!isMovie && busy && std::any_of(b.begin(),b.end(),[](const auto& a){
        if(a.perspective || a.width!=256 || a.height!=512 || a.format!=0)return false;
        switch(a.hash){
        case 0x7f11293d922a8d4eULL: // common
        case 0x47ad0a6f2498785dULL: // en
        case 0xb33c30dd827afcdfULL: // fr
        case 0xcfe33821ba465795ULL: // de
        case 0xce3077c0357f9e36ULL: // it
        case 0x43e1cfb35ecb8703ULL: // es
            return true;
        default: return false;
        }
    });
    if(alarmClock || (expanded && busy && !choiceList && !(dialog && has(b,WIN) && !paused))){
        mode=alarmClock?"reveil":"tactile";
