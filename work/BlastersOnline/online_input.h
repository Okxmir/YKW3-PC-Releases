#include "NetworkAtlas.h"
// In the optional Supabase engine only. Recognize the native network choices
// from the shared buttons and radio icons, independently of localized text.
struct PrivateNetworkMenu {
    std::atomic<int> visible{0};
    const bool active = std::getenv("YKW3_SUPABASE") != nullptr;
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
    enum Phase {Idle,Focus,Wait,Confirm,Release};
    Phase phase=Idle;
    int start=0,layout=0;
    bool held=false;
    void apply(Input& in,int frame){
        if(!active)return;
        const int menu=visible.load(std::memory_order_relaxed);
        const int size=menu/10,row=menu%10;
        const int y=size==2?106:82;
        bool pressed=(in.buttons&BTN_A)||in.touching;
        bool edge=pressed&&!held;
        held=pressed;
        if(phase==Idle){
            if(!edge||!size||(in.buttons&BTN_B))return;
            bool hit=in.touching && in.touch_x>=20 && in.touch_x<=304 && in.touch_y>=y && in.touch_y<y+40;
            if(!hit && !(row==2 && (in.buttons&BTN_A)))return;
            if(std::getenv("YKW3_TEST_DATA"))LOG("private selection %d frame %d",menu,frame);
            layout=size;start=frame;
            phase=row==1?Confirm:Focus;
        }
        in.touching=false;
        in.buttons&=~BTN_A;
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

