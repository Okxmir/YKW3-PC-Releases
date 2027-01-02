#include "NetworkAtlas.h"
// In the optional Supabase engine only. Recognize the native network choices
// from the shared buttons and radio icons, independently of localized text.
struct PrivateNetworkMenu {
    std::atomic<int> visible{0};
    const bool active = pcnet::memory()!=nullptr;
    template<class Scene> void observe(const Scene& scene) {
        if(!active)return;
        unsigned icons=0,rows=0,selected=0;
        bool dialog=false;
        for(const auto& l:scene.bottom){
            if(l.hash==0xaba6add3340884c1ULL && l.x1-l.x0>150)dialog=true;
            const bool icon=l.width==256 && l.height==512 && l.format==13 && l.count==6 && std::lround(l.x0)==33 && std::lround(l.x1)==57 && std::lround(l.y1-l.y0)==24;
            const bool on=l.hash==0xbd7d5af9df9c9369ULL;
            const bool bar=(on||l.hash==0x064c29f164d7f675ULL)&&std::lround(l.x0)==23&&std::lround(l.x1)==297&&std::lround(l.y1-l.y0)==30;
            if(!icon&&!bar)continue;
            int y=std::lround(l.y0)+(bar?3:0);
            unsigned bit=y==62?1:y==110?2:y==42?4:y==86?8:y==134?16:0;
            if(icon)icons|=bit;
            if(bar)rows|=bit;
            if(bar&&on)selected|=bit;
        }
        int next=0;
        if(!dialog&&icons==rows&&selected&&!(selected&(selected-1))){
            if(rows==3)next=selected==1?21:22;
            if(rows==28)next=selected==4?31:selected==8?32:33;
        }
        if(next!=visible.load()&&std::getenv("YKW3_TEST_DATA"))LOG("private choice %d",next);
        visible.store(next,std::memory_order_relaxed);
    }
    // Observe the game's own controls. Never draw or install click targets.
    // Publish the application and selection together. The input thread can
    // sample during the very first frame of the radio menu.
    std::atomic<int> route{0},screen{0};
    std::atomic<bool> participantList{false};
    enum Screen {Other, Camp, Wireless, Notice, HostList, HostRow, JoinYes, Team};
    template<class Scene> void inspect(const Scene& scene,const char* mode){
        if(!active)return;
        observe(scene);
        const int menu=visible.load();
        const bool nativeLCD=!std::strcmp(mode,"native_lcd");
        const bool padMenu=!std::strcmp(mode,"online_menu");
        bool listing=false;
        if(pcnet::padSession()&&(padMenu||nativeLCD)&&!menu){
            bool row=false,refresh=false,modal=false,create=false;
            for(const auto& l:scene.bottom){
                auto x=std::lround(l.x0),y=std::lround(l.y0);
                row|=isPadNetworkAtlas(l.hash)&&x==20&&y==87;
                create|=l.hash==0xbd7d5af9df9c9369ULL&&x==21&&y==33;
                refresh|=l.width==256&&l.height==512&&x==162&&y==212;
                modal|=l.hash==0xaba6add3340884c1ULL;
            }
            listing=row&&refresh&&create&&!modal;
        }
        participantList=listing;
        const bool atCamp=!std::strcmp(mode,"blasters_camp");
        if(pcnet::online.load() && pcnet::read(0)==1){
            if(!std::strcmp(mode,"blasters_raid"))pcnet::inRaid=true;
            else if(atCamp)pcnet::inRaid=false;
        }
        if(!menu&&!pcnet::read(6)&&!padMenu&&!nativeLCD&&std::strcmp(mode,"blasters_confirmation")){
            route=0;screen=Other;return;
        }
        bool camp=false,ok=false,info=false,guest=false,yes=false;
        bool header=false,secondTrade=false,secondBattle=false,no=false;
        int line=0;
        for(const auto& l:scene.bottom){
            camp|=l.hash==0xff5c875bd08dfb5aULL;
            auto x=std::lround(l.x0),y=std::lround(l.y0);
            header|=isPadNetworkAtlas(l.hash) && x==0 && y==0;
            if(l.hash==0xbd7d5af9df9c9369ULL){
                if(x==21 && std::lround(l.x1)==299)line=y==33?1:y==89?2:0;
                if(x==52&&y==161)yes=true;
                no|=x==180&&y==161;
                if(x==23 && std::lround(l.x1)==297){
                    secondTrade|=y==107;
                    secondBattle|=y==83;
                }
            }
            guest|=l.width==1024&&l.height==1024&&x==28&&y==88&&std::lround(l.x1)==52;
            ok|=l.width==256&&l.height==512&&l.count==6&&x==292&&y>178&&y<216;
            info|=l.hash==0xaba6add3340884c1ULL&&l.x0<-30&&l.x1>350;
        }
        // The player can change the Pad wallpaper. Only the native network
        // header and the radio rows identify the two Pad applications.
        const int app=camp?1:header?(menu/10==3?2:3):0;
        // A fast click can reach the original Internet question before the
        // list settles. Only identify this prompt over the second radio row.
        // Never intercept a trade, team, opponent or ranked confirmation.
        if(!menu && info && (yes!=no) && (secondTrade!=secondBattle) &&
            ((!camp && header) || (camp && secondTrade)))
            route=(camp?122:secondTrade?322:232)+(yes?1000:2000);
        else route=menu?app*100+menu:0;
        int next=Other;
        if(atCamp)next=Camp;
        else if(camp&&menu==21)next=Wireless;
        else if(camp&&info&&ok)next=Notice;
        else if(guest&&line==2&&yes&&!std::strcmp(mode,"blasters_confirmation"))next=JoinYes;
        else if(guest&&!info&&!std::strcmp(mode,"blasters_menu"))next=line==1?HostList:line==2?HostRow:Other;
        if(screen.exchange(next)!=next&&std::getenv("YKW3_TEST_DATA")&&pcnet::read(6))LOG("coop: recovery screen %d",next);
    }

    // Only after a guest drops out of an active raid. The relay restricts
    // discovery to the previous session during this short, cancellable return.
    int step=0,since=0,stable=0;
    bool recover(Input& in,int frame){
        int request=pcnet::read(6),now=screen.load();
        if(!request){step=stable=0;return false;}
        bool input=in.buttons||in.touching||std::abs(in.circle_x)>40||std::abs(in.circle_y)>40;
        if(!step){
            if(now!=Camp||request!=2||input){
                stable=0;
                if(visible.load() || (now==Camp&&input))pcnet::write(6,0);
                return false;
            }
            if(++stable<40)return false;
            step=1;since=frame;pcnet::write(6,3);
        }
        if(input||frame<since||frame-since>480){
            pcnet::write(6,0);step=stable=0;return false;
        }
        constexpr int sequence[]={Other,Camp,Wireless,Notice,HostList,HostRow,JoinYes,Team};
        if(step==7)return false;
        if(now==sequence[step+1] && frame-since>16){
            step++;since=frame;
            if(std::getenv("YKW3_TEST_DATA"))LOG("coop: recovery step %d",step);
        }
        int elapsed=frame-since;
        if(now==sequence[step]&&elapsed>=12&&elapsed<22){
            if(step==1){in.touching=true;in.touch_x=159;in.touch_y=224;}
            else if(step==4)in.buttons=BTN_DOWN;
            else in.buttons=BTN_A;
        }
        return true;
    }
    enum Phase {Idle,Dismiss,Focus,Wait,Confirm,Release};
    Phase phase=Idle;
    int start=0,layout=0,dismissApp=0;
    bool held=false; int returned=0;
    int idleList=0,refreshUntil=0;
    void apply(Input& in,int frame){
        if(!active)return;
        // Use the native refresh only while the list is idle. No automatic
        // selection, acceptance, or interaction with the trade confirmation.
        if(phase==Idle&&participantList.load()&&!in.buttons&&!in.touching&&
           std::abs(in.circle_x)<40&&std::abs(in.circle_y)<40){
            if(idleList<32)++idleList;
            if(idleList==32&&pcnet::newPartner.exchange(false)){
                refreshUntil=frame+9;
                if(std::getenv("YKW3_TEST_DATA"))LOG("pad: refreshing participant list");
            }
            if(frame<refreshUntil)in.buttons|=BTN_X;
        }else idleList=refreshUntil=0;
        if(phase==Idle&&recover(in,frame))return;
        const int state=route.load();
        const int prompt=state/1000,app=state/100%10,menu=state%100;
        const int size=menu/10,row=menu%10;
        const int y=size==2?106:82;
        bool pressed=(in.buttons&BTN_A)||in.touching;
        bool edge=pressed&&!held;
        held=pressed;
        if(phase==Idle){
            if(!size||!app){returned=0;return;}
            if(prompt){
                const bool accepts=(prompt==1&&(in.buttons&BTN_A)) ||
                    (in.touching&&in.touch_x>=49&&in.touch_x<147&&in.touch_y>=158&&in.touch_y<208);
                if(!accepts||(in.buttons&BTN_B))return;
                layout=size;dismissApp=app;start=frame;phase=Dismiss;
            }
        }
        if(phase==Idle){
            if(pcnet::read(0)&&(edge||(in.buttons&BTN_B)||++returned>=24))pcnet::write(0,0);
            if(!edge||(in.buttons&BTN_B))return;
            bool hit=in.touching && in.touch_x>=20 && in.touch_x<=304 && in.touch_y>=y && in.touch_y<y+40;
            // Local and Online use the same Supabase channel within each
            // activity, including camp. Leave ranked, Back and other menus alone.
            if(!((size==2&&(app==1||app==3))||(size==3&&app==2)))return;
            const bool localHit=in.touching&&in.touch_x>=20&&in.touch_x<=304&&
                in.touch_y>=(size==2?54:34)&&in.touch_y<(size==2?98:78);
            // The on-screen A button is a stylus contact, not a BTN_A bit.
            const bool choose=in.touching&&in.touch_x>=260&&in.touch_y>=208;
            if(!hit&&!localHit&&!((row==1||row==2)&&(choose||(in.buttons&BTN_A))))return;
            LOG("pcnet: native choice app=%d row=%d",app,row);
            returned=0;pcnet::write(5,0);
            pcnet::write(0,app);
            layout=size;start=frame;
            phase=row==1?Confirm:Focus;
        }
        in.touching=false;
        in.buttons&=~BTN_A;
        if(phase==Dismiss){
            if((in.buttons&BTN_B)||frame<start||frame-start>90)phase=Release;
            else if(prompt || !size || frame-start<12){
                if(prompt && frame-start<6)in.buttons|=BTN_B;
                return;
            }else if(size==layout && row<=2 && app==dismissApp){
                pcnet::write(5,0);pcnet::write(0,app);
                phase=row==1?Confirm:Focus;start=frame;
            }else phase=Release;
        }
        if(size!=layout||(in.buttons&BTN_B)||frame<start)phase=Release;
        if(phase==Release){if(!pressed)phase=Idle;return;}
        in.buttons&=~(BTN_UP|BTN_DOWN|BTN_LEFT|BTN_RIGHT);
        in.circle_x=in.circle_y=0;
        // Move to the game's UDS transport. Never confirm before observing
        // the expected selection. The ranked option is never auto-confirmed.
        if(phase==Focus){
            if(frame-start<7){
                in.touching=true;in.touch_x=160;in.touch_y=layout==2?74:54;
                return;
            }
            phase=Wait;
        }
        if(phase==Wait){
            if(frame-start>42){phase=Release;return;}
            if(frame-start<14||row!=1)return;
            phase=Confirm;start=frame;
        }
        if(phase==Confirm){
            if(frame-start<8&&row==1)in.buttons|=BTN_A;
            else phase=Release;
        }
    }
};
static PrivateNetworkMenu netChoice;
