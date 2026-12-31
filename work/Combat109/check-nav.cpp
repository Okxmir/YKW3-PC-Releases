#include "frontend/battle_pad.h"
#include <cassert>
#include <cstdio>
using namespace frontend;
int main(){
    int tests=0;
    // Three native slots on the right, two on the left. The Blaster is
    // above Soultimate in the PC overlay, not between Target and Items.
    constexpr int visual[]={5,0,1,2,3};
    for(int i=0;i<5;i++)for(int dir:{-1,1})for(int delay=1;delay<=12;delay++)for(bool stick:{true,false}){
        BattlePad pad;
        pad.focus=visual[i];pad.hasGun=true;
        const int expected=visual[(i+dir+5)%5];
        int due=-1,to=-1,confirms=0;
        bool moving=false;
        for(int frame=0;frame<40;frame++){
            if(frame==due)pad.focus=to;
            Input in{};
            if(frame<4){
                if(stick)in.circle_y=-dir*155;
                else in.buttons=dir>0?BTN_DOWN:BTN_UP;
            }
            if(frame==2)in.buttons|=BTN_A;
            pad.sample(frame);pad.apply(in,frame);
            if(in.buttons&BTN_A){assert(pad.focus==expected);++confirms;}
            if((in.circle_x || in.circle_y) && !moving){
                assert(frame>=due);
                due=frame+delay;
                if(in.circle_x){
                    assert(pad.focus!=5 && (in.circle_x>0)==bool(pad.focus&1));
                    to=pad.focus^1;
                }else if(!(pad.focus&1))to=pad.focus^2;
                else if(in.circle_y<0)to=pad.focus==1?5:pad.focus==5?3:1;
                else to=pad.focus==1?3:pad.focus==3?5:1;
            }
            moving=in.circle_x || in.circle_y;
        }
        assert(pad.focus==expected && confirms==1);
        ++tests;
    }
    for(int from=0;from<4;++from)for(int delta:{1,3})for(int delay=1;delay<=12;++delay)for(bool stick:{true,false}){
        BattlePad pad;
        pad.focus=from;
        int goal=(from+delta)%4;
        int horizontal=0,vertical=0,confirms=0,lastAxis=0,due=-1,to=-1;
        for(int frame=0;frame<36;frame++){
            if(frame==due)pad.focus=to;
            Input in{};
            if(frame<4){
                if(stick)in.circle_y=delta==1?-155:155;
                else in.buttons=delta==1?BTN_DOWN:BTN_UP;
            }
            if(frame==2)in.buttons|=BTN_A;
            pad.sample(frame);pad.apply(in,frame);
            if(in.buttons&BTN_A){assert(pad.focus==goal);confirms++;}
            int axis=in.circle_x?1:in.circle_y?2:0;
            if(axis && !lastAxis){
                assert(frame>=due);
                due=frame+delay;
                if(axis==1){
                    assert(in.circle_x==((pad.focus&1)?156:-156));
                    to=pad.focus^1;horizontal++;
                }else{
                    assert(in.circle_y==((pad.focus&2)?156:-156));
                    to=pad.focus^2;vertical++;
                }
            }
            lastAxis=axis;
        }
        assert(confirms==1 && pad.focus==goal && horizontal==1 && vertical==((from^goal)>>1));
        tests++;
    }
    for(int from=0;from<4;++from)for(int back:{0,2}){
        BattlePad p;p.focus=from;
        Input in{};in.buttons=BTN_RIGHT;p.sample(1);p.apply(in,1);assert(in.circle_x>0);
        p.focus=BattlePad::grid;in={};p.sample(5);p.apply(in,5);
        in.buttons=BTN_LEFT;p.sample(7);p.apply(in,7);assert(in.buttons==BTN_LEFT);
        p.focus=back;
        for(int f=11;f<27;f++){
            in={};p.sample(f);p.apply(in,f);
            if(in.circle_x){assert(in.circle_x<0);p.focus^=1;}
            if(in.circle_y)p.focus^=2;
        }
        assert(p.focus==from);
        tests++;
    }
    for(int stall=1;stall<=80;++stall){
        BattlePad p;p.focus=2;
        int pushes=0;
        for(int frame=0;frame<24+stall;frame++){
            Input in{};
            if(frame<=7+stall)in.buttons=BTN_UP;
            if(frame==5)p.focus=3;
            if(frame==8+stall)p.focus=1;
            if(frame<=7 || frame>=8+stall)p.sample(frame);
            p.apply(in,frame);
            if(in.circle_x || in.circle_y)++pushes;
            assert(in.circle_x==(frame<4?-156:0)); assert(in.circle_y==(frame>=7 && frame<11 && frame<8+stall?156:0));
        }
        assert(pushes==4+std::min(4,1+stall) && p.goal==BattlePad::hidden);
        tests++;
    }
    puts("BattlePad stick, D-pad, delayed frames, early confirm and grid return passed");
    printf("%d checks\n",tests);
}
