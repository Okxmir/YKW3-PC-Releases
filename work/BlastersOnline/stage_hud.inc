// In-dungeon controls only. All printed labels, cooldowns and party state
// come from the current frame. The camp and modal screens use their own paths.
constexpr SDL_Color ink{22,20,45,239}, trim{255,218,122,255};
constexpr uint64_t raidAtlas=0x8667e308ebd3498cULL;
// GPU transforms leave fractional residues even for integer-aligned sprites.
auto at=[](float pos,int coord){return std::abs(pos-float(coord))<.55f;};
// Messages and stickers keep the raid HUD in the draw list underneath.
// Match the native sheet and its own close key, including translated atlases.
for(const auto& sheet:b){
    if(sheet.width!=256 || sheet.height!=256 || sheet.format!=13 || sheet.count<180 ||
       !at(sheet.x0,0) || !at(sheet.y0,0) || !at(sheet.x1,320) || !at(sheet.y1,240))continue;
    if(!std::any_of(b.begin(),b.end(),[&](const auto& key){
        return key.hash==sheet.hash && at(key.x0,0) && at(key.y0,204) &&
               at(key.x1,53) && at(key.y1,248);
    }))continue;
    mode="blasters_messages";
    constexpr Box menu{213,42,208,156};
    panel(menu,5);
    quad(bottom,lower,menu,false,5);
    target("messages_donjon",lower,menu);
    return;
}
float titleSpan=200, caption=-1;
bool chat=false,bag=false,sonar=false,soul=false;
float slots[3]{};
int members=0;
for(const auto& layer:b){
    if(at(layer.y0,4) && at(layer.y1,18))
        titleSpan=std::clamp(std::max(160-layer.x0,layer.x1-160)*2+18,200.f,320.f);
    if(layer.width!=256 || layer.height!=256 || layer.format!=13)continue;
    if(layer.count==18 && at(layer.x0,0) && at(layer.x1,53) && at(layer.y0,200) && at(layer.y1,244))chat=true;
    if(layer.hash==raidAtlas){
        if(at(layer.y0,224) && at(layer.y1,240))caption=layer.x0;
        if(at(layer.x0,272) && at(layer.y0,200))bag=true;
        if(at(layer.x0,280) && at(layer.y0,154))sonar=true;
        if(at(layer.x0,256) && at(layer.y0,-4))soul=true;
    }
    if(layer.hash==0xc3ba9f54f78621d0ULL && layer.y0>=201 && layer.y0<=207 &&
       layer.x0>=115 && layer.x0<=213 && members<3 &&
       std::find(slots,slots+members,layer.x0)==slots+members)slots[members++]=layer.x0;
}
std::sort(slots,slots+members);
// Leave the clock and the item slot clear. Crop only the empty ends of
// the floor strip; the dungeon including the live arrows stays at 1:1 aspect.
constexpr Box chart{320,55,102,67.375f};
panel(chart,4);
auto mapPart=[&](Box src,Box dst,float radius){
    quad(district?district:bottom,src,dst,district!=nullptr,radius);
};
mapPart({0,20,320,180},{320,65,102,57.375f},4);
mapPart({160-titleSpan/2,0,titleSpan,20},{320,55,102,10},3);
target("plan_donjon",{0,20,320,180},{320,65,102,57.375f});
auto tile=[&](const char* role,Box hit,Box art,Box dst,float radius){
    if(fg)quad(fg,art,dst,true,radius);
    else quad(bottom,hit,dst,false,radius);
    target(role,hit,dst);
};
// The guide's skip button is batched with the atlas. Its speech bubble
// is on the other screen, and lasts exactly as long as the instruction.
const auto coach=std::find_if(t.begin(),t.end(),[&](const auto& layer){
    return layer.hash==0xcc047b911db95abdULL && at(layer.x0,66) && at(layer.y0,28);
});
if(coach!=t.end()){
    float skipX=std::min(278.f,coach->x1+6);
    tile("passer",{3,109,32,28},{0,101,41,43},{skipX,36,32,33.56f},5);
}
constexpr Box pauseBox{312,5,21,21};
rect(grow(pauseBox,1),ink,11.5f);
rect(pauseBox,cream,10.5f);
rect(grow(pauseBox,-.9f),ink,9.6f);
for(float px:{318.f,324.f})rect({px,10.5f,3,10},cream,1);
target("pause_donjon",{},pauseBox,BTN_START);

// Centre the whole row around the party. Keep the two outside stacks
// clear even when all allies and the multiplayer chat button are present.
const float stride=chat && members==3 ? 30.f : 34.f;
const float group=members*stride;
const float tools=(sonar?34.f:0)+(bag?36.f:0)+(chat?36.f:0);
const float span=tools+group+(soul?42.f:0);
if(span>0){
    // The top LCD prints raid announcements under the toolbar (e.g. boss
    // arrival). Keep the original localized text just above the switch label.
    for(const auto& notice:t){
        if(notice.format!=2 || notice.height!=1024 || notice.width!=256 ||
           !at(notice.y0,221) || !at(notice.y1,234) ||
           std::abs((notice.x0+notice.x1)*.5f-214.f)>1.f ||
           !(notice.x0>=0 && notice.x1<=428 && notice.x1>notice.x0))continue;
        const float width=std::min(428.f,notice.x1-notice.x0+10.f);
        const float scale=std::min(1.f,238.f/width);
        Box src{214-width/2,219,width,17};
        Box dst{214-width*scale/2,182-17*scale,width*scale,17*scale};
        rect(grow(dst,1),ink,5);
        quad(top,src,dst,false,4);
        break;
    }
    float cursor=214-span/2;
    constexpr float cy=215.f;
    const Box bar{cursor-3,cy-20,span+6,40};
    rect(grow(bar,1.5f),{16,11,33,212},20.5f);
    rect(grow(bar,.7f),trim,19.7f);
    rect(bar,ink,20);
    auto nextIcon=[&](float advance,float size){
        Box dst{cursor+(advance-size)/2,cy-size/2,size,size};
        cursor+=advance;
        return dst;
    };
    if(chat){
        tile("messages",{5,205,41,31},{0,200,53,44},{cursor+1,cy-14,34,28.23f},5);
        cursor+=36;
    }
    if(sonar){
        const Box ping=nextIcon(34,30);
        // The native edge button is cut flat against the LCD. Restore
        // the round bezel without cutting the ends off its text.
        rect(grow(ping,.45f),cream,15.45f);
        rect(ping,{56,78,87,255},15);
        tile("signal",{281,155,38,40},{278,153,45,46},ping,12);
    }
    if(bag)tile("sac",{275,203,44,36},{271,199,54,54},nextIcon(36,33),9);
    if(members && caption>=0 && fg){
        const float mid=cursor+group/2;
        rect({mid-23,184,46,13},ink,6);
        quad(fg,{caption+4,224,56,16},{mid-19,185,38,10.86f},true);
    }
    constexpr const char* allies[]={"relais_1","relais_2","relais_3"};
    for(int i=0;i<members;i++){
        float sx=slots[i];
        tile(allies[i],{sx+6,209,28,28},{sx-1,203,44,43},nextIcon(stride,stride-2),3);
    }
    if(soul){
        const Box burst=nextIcon(42,36);
        rect(grow(burst,1.3f),trim,19.3f);
        rect(burst,ink,18);
        tile("ame",{261,1,58,51},{255,-6,68,68},burst,12.f);
    }
}
// The three native skill icons already animate on the top screen.
// Forward presses (including held charges) without painting a second set.
// Cooldowns and held attacks change vertex counts and temporarily use
// the 400-wide viewport (+14 at the right edge). The displayed centres
// on the 428 canvas stay fixed for the duration of a press.
const bool skills=std::any_of(t.begin(),t.end(),[](const auto& layer){
    return layer.width==256 && layer.height==256 && layer.format==13 &&
           layer.count>=24 && layer.x0>=320 && layer.y0>=150 && layer.y1>=199 &&
           layer.y1<=223 && layer.x1-layer.x0>=30 && layer.x1-layer.x0<=45;
});
if(skills){
    target("attaque",{}, {392,184,35,34},BTN_A);
    target("technique_x",{}, {366,161,33,23},BTN_X);
    target("technique_y",{}, {340,185,37,35},BTN_Y);
}
