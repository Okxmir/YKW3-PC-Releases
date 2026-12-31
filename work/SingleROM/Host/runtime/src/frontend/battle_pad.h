#pragma once
#include "frontend.h"
#include <algorithm>
#include <cstdlib>

namespace frontend {
// The LCD has two commands per side, plus an optional Blaster. The PC layout
// stacks them in reading order. Route real button edges, never synthesize
// a touch or move the team's medals to implement menu navigation.
struct BattlePad {
    static constexpr int off=-2, hidden=-1, grid=4, gun=5;
    bool hasGun=false;
    static bool command(int slot){return (slot>=0 && slot<grid) || slot==gun;}
    static constexpr unsigned dirs=BTN_UP|BTN_DOWN|BTN_LEFT|BTN_RIGHT;
    int focus=off, goal=hidden, entry=hidden, last=hidden;
    int repeat=0, release=0, next=0, deadline=0;
    unsigned held=0, pulse=0;
    bool confirm=false;
    // The guest can run while the host is presenting a slow frame. Only
    // fresh input samples may advance retries and auto-repeat. Releases
    // stay on guest time so one pulse cannot become a sustained press.
    int sampledAt=-1, ticks=0, ready=0;
    void sample(int frame){
        if(sampledAt>=0)ticks+=std::clamp(frame-sampledAt,0,2);
        sampledAt=frame;
    }

    static unsigned direction(const Input& in,unsigned prior) {
        const unsigned buttons=in.buttons & dirs;
        if(buttons & (BTN_UP|BTN_DOWN))return (buttons & BTN_UP)?BTN_UP:BTN_DOWN;
        if(buttons)return (buttons & BTN_LEFT)?BTN_LEFT:BTN_RIGHT;
        const int x=in.circle_x,y=in.circle_y;
        if(std::max(std::abs(x),std::abs(y))<(prior?45:70))return 0;
        // Don't turn a mostly vertical flick into a grid entry mid-gesture.
        if(prior && std::abs(std::abs(x)-std::abs(y))<21)return prior;
        if(std::abs(x)>std::abs(y))return x>0?BTN_RIGHT:BTN_LEFT;
        return y>0?BTN_UP:BTN_DOWN;
    }
    void apply(Input& in,int guestFrame) {
        const int frame=ticks;
        if(focus==off || in.touching || (in.buttons & (BTN_B|BTN_X|BTN_Y|BTN_START))) {
            int active=focus; *this={}; focus=active; return;
        }
        const unsigned dir=direction(in,held);
        const bool edge=dir && dir!=held;
        if(dir!=held)repeat=frame+23;
        held=dir;
        if(focus==hidden){
            goal=entry=last=hidden; pulse=0; confirm=false; next=0;
            return; // the first press reveals the game's cursor
        }
        if(goal>=0 && (frame>=deadline || (goal==gun && !hasGun))){goal=hidden;pulse=0;confirm=false;}
        if(focus!=last){
            int previous=last;
            // A busy renderer can report the same slot for several frames.
            // Advance promptly on feedback, but don't repeat a wrap while
            // the first command is still waiting for its frame to appear.
            next=std::min(next,ready);
            if(focus!=grid)pulse=0;
            last=focus;
            if(focus==goal){goal=hidden;if(focus!=grid)pulse=0;}
            if(previous==grid && command(focus)){
                // Moving left out of the formation returns to the command
                // used to enter it. A right-edge wrap keeps its native row.
                if(entry>=0 && !(focus&1) && focus!=entry){
                    // Release the grid direction before sending the same
                    // direction as a new press to the command menu.
                    next=frame+3;
                    goal=entry; deadline=frame+32;
                }
                entry=hidden;
                repeat=frame+23;
            }
        }
        if(focus==grid && goal<0) {
            if(confirm){in.buttons|=BTN_A;confirm=false;}
            if(!pulse || !dir || edge){pulse=0;return;}
            // A held Right that just entered the grid must not skip cell 1.
            if(frame>=repeat){pulse=0;return;}
        }
        bool vertical=dir==BTN_UP || dir==BTN_DOWN;
        if(command(focus) && (edge || (vertical && frame>=repeat))){
            if(vertical){
                const int from=command(goal)?goal:focus;
                const int count=hasGun?5:4;
                const int index=from==gun?4:from;
                goal=(index+(dir==BTN_DOWN?1:count-1))%count;
                if(goal==4)goal=gun;
                if(!edge)repeat=frame+10;
            }else if(dir==BTN_RIGHT){
                entry=command(goal)?goal:focus;
                goal=grid;
            }
            deadline=frame+32;
        }
        in.buttons&=~dirs;
        in.circle_x=in.circle_y=0;
        if(goal<0 || goal==focus){
            goal=hidden;
            if(confirm){in.buttons|=BTN_A;confirm=false;}
            return;
        }
        // A quick confirm must reach the requested action, never the
        // intermediate column on the way there.
        confirm|=(in.buttons&BTN_A)!=0;
        in.buttons&=~BTN_A;
        if(frame>=next && command(focus)){
            if(goal==grid)pulse=BTN_RIGHT;
            // Reach the middle slot via Target or Items. Cross from the
            // left column first so a move never selects a formation cell.
            else if(focus==gun)pulse=(goal==0 || goal==1)?BTN_UP:BTN_DOWN;
            else if(goal==gun)pulse=!(focus&1)?BTN_LEFT:focus==1?BTN_DOWN:BTN_UP;
            else if(hasGun && focus==2 && goal==1)pulse=BTN_UP;
            else if((focus&1)!=(goal&1))pulse=(focus&1)?BTN_RIGHT:BTN_LEFT;
            else pulse=goal>focus?BTN_DOWN:BTN_UP;
            release=guestFrame+4;ready=frame+7;next=frame+14;
        }
        if(guestFrame<release){
            if(pulse==BTN_LEFT)in.circle_x=-156;
            if(pulse==BTN_RIGHT)in.circle_x=156;
            if(pulse==BTN_UP)in.circle_y=156;
            if(pulse==BTN_DOWN)in.circle_y=-156;
        }
    }
};
}
