// Real PICA rectangles in the unified 16:9 presentation. A single draw can
// contain the city logo as well as district names. Work at sprite granularity.
struct MapRect {
    float x0=1.e7f,y0=1.e7f,x1=-1.e7f,y1=-1.e7f;
};
MapRect map_bounds(const DrawRec& d,uint32_t first,uint32_t count) {
    MapRect a;
    float scale=float(d.color->scale),tw=d.color->tw/scale,th=d.color->th/scale;
    for(uint32_t i=first;i<first+count;i++){
        const auto p=vertices[i].pos;
        float x=th-(d.viewport.y+d.viewport.h*(1-p[1])*.5f)/scale;
        float y=(tw-(d.viewport.x+d.viewport.w*(1+p[0])*.5f)/scale)*240.f/tw;
        a.x0=std::min(a.x0,x);a.x1=std::max(a.x1,x);
        a.y0=std::min(a.y0,y);a.y1=std::max(a.y1,y);
    }
    return a;
}
void move_rect(const DrawRec& d,uint32_t start,uint32_t n,float kx,float ky,float dx,float dy) {
    float scale=float(d.color->scale),tw=d.color->tw/scale,th=d.color->th/scale;
    for(uint32_t i=start;i<start+n;i++){
        auto p=vertices[i].pos;
        float x=th-(d.viewport.y+d.viewport.h*(1-p[1])*.5f)/scale;
        float y=(tw-(d.viewport.x+d.viewport.w*(1+p[0])*.5f)/scale)*240.f/tw;
        p[1]+=(dx+x*(kx-1))*2*scale/d.viewport.h;
        p[0]-=(dy+y*(ky-1))*2*scale/d.viewport.w*tw/240.f;
    }
}
// Keep bilinear samples within the atlas cell on subpixel boundaries.
void inset_cell(uint32_t idx,const composition::Layer &a,float texels) {
    for(int axis=0;axis<2;axis++){
        float lo=1,hi=0;
        for(uint32_t i=idx;i<idx+6;i++){
            float x=vertices[i].tc01[axis];
            lo=std::min(lo,x);hi=std::max(hi,x);
        }
        float size=float(axis?a.height:a.width);
        if(lo<0 || hi>1 || (hi-lo)*size<2.1f)continue;
        float inset=texels/size;
        for(uint32_t i=idx;i<idx+6;i++){
            auto &x=vertices[i].tc01[axis];
            x=std::clamp(x,lo+inset,hi-inset);
        }
    }
}
// Limit filtering to the expression cell without shrinking the face.
// Only the outer texel needs clamping. Keep all inner positions and UVs,
// including small pupils and the corners of glasses, in the original basis.
void patch_expression(DrawRec& d,bool body=false) {
    auto &a=d.layer;
    float u0=1,u1=0,v0=1,v1=0;
    for(uint32_t i=d.first;i<d.first+6;i++){
        auto t=vertices[i].tc01;
        u0=std::min(u0,t[0]);u1=std::max(u1,t[0]);
        v0=std::min(v0,t[1]);v1=std::max(v1,t[1]);
    }
    const float w=(u1-u0)*a.width,h=(v1-v0)*a.height;
    if(w<10 || h<10 || u0<0 || v0<0 || u1>1 || v1>1)return;
    uint32_t mask=0;
    GpuVertex corners[4];
    for(uint32_t i=d.first;i<d.first+6;i++){
        const auto &p=vertices[i];
        if((p.tc01[0]!=u0 && p.tc01[0]!=u1) || (p.tc01[1]!=v0 && p.tc01[1]!=v1))return;
        int n=(p.tc01[0]==u1)+2*(p.tc01[1]==v1);
        mask|=1u<<n;corners[n]=p;
    }
    if(mask!=15)return;
    // At a 5x raster the last sample outside a rectangular aperture
    // is only 0.1 source pixels away. Cover it with the matching rim.
    constexpr float border=.133f;
    const float over=body?0.f:.13f;
    const auto &o=corners[0];
    const float rx[]={-over,border,w-border,w+over},ry[]={-over,border,h-border,h+over};
    const int ix[6]={0,1,1,0,1,0},iy[6]={0,0,1,0,1,1};
    GpuVertex grid[4][4];
    for(int row=0;row<4;row++)for(int col=0;col<4;col++){
        GpuVertex &p=grid[row][col];p=o;
        for(int k=0;k<2;k++)
            p.pos[k]+=rx[col]/w*(corners[1].pos[k]-o.pos[k])+ry[row]/h*(corners[2].pos[k]-o.pos[k]);
        p.tc01[0]=u0+std::clamp(rx[col],border,w-border)/a.width;
        p.tc01[1]=v0+std::clamp(ry[row],border,h-border)/a.height;
    }
    d.first=uint32_t(vertices.size());d.count=54;d.tris=18;
    for(int y=0;y<3;y++)for(int x=0;x<3;x++)for(int m=0;m<6;m++) {
        vertices.push_back(grid[y+iy[m]][x+ix[m]]);
        if(m%3==2)tri_ids.push_back(uint32_t((y*3+x)*2+m/3));
    }
}
void protect_expression(DrawRec& d) {
    const auto &a=d.layer;
    if(!a.width || !a.height)return;
    // The title of the name selector, network warning and two pennants
    // are consecutive strips in a single sheet. A fractional sample
    // outside a strip borrows orange ink from the first row of the next one.
    if(a.hash==0x9497954b26129119ULL && d.count==6)inset_cell(d.first,a,.28f);
    if(a.hash==0x36de8ba0a39c1b3aULL && d.count==96 && a.y0>140 && a.y1>=232) {
        // A thin line above a speaker's name comes from the adjacent
        // purple cell. Only touch that cell, never the text or the frame.
        for(uint32_t i=d.first;i<d.first+d.count;i+=6) {
            const auto part=map_bounds(d,i,6);
            if(part.y0<148 && part.y1<181)inset_cell(i,a,.29f);
        }
    }
    if(d.count!=6)return;
    const bool body=a.x1-a.x0>=90 || a.y1-a.y0>=85;
    // The full body and the expressions often share an atlas edge.
    // Clamp only the extreme UV samples, with no overlap on the body.
    if(map_atlas::portraits(a.hash))patch_expression(d,body);
    if(body)return;
    if(a.hash==0x36de8ba0a39c1b3aULL && a.x0>350 && a.y0>180)
        inset_cell(d.first,a,.32f);
}
// An English help atlas stores a 432x216 illustration under 15 strips of
// the same 512x256 poster. The old aperture crops the left badge, and the
// sample conversation can fall underneath the real one. Reproject the
// continuous art once, at a uniform scale up to the decorative fringe.
// Keep the original slide, speaker, message window and text animation.
bool fit_tutorial(DrawRec &d){
    auto &a=d.layer;
    if(d.count!=96 || a.width!=256 || a.height!=512 ||
       !map_atlas::tutorials(a.hash) || a.y0>0 || a.y1<220)return false;
    const auto source=vertices[d.first];
    // Centre the heading in the blue-red band without stretching the
    // lettering or the badge. Only the plain side margins take up space.
    constexpr float sx[]={40.15f,98,105,435,511.75f},sy[]={.2f,36,39,206,255.7f};
    constexpr float cx[]={0,49.1725f,55.1225f,335.6225f,428};
    constexpr float cy[]={-1.6f,28.83f,31.38f,173.33f,240};
    // An entering page is in motion; only its settled centre is 214.
    const float slide=(a.x1+a.x0)*.5f-214.f;
    float s=float(d.color->scale),tw=float(d.color->tw)/s,th=float(d.color->th)/s;
    constexpr int ix[6]={0,1,1,0,1,0},iy[6]={0,0,1,0,1,1};
    uint32_t first=d.first;
    for(int row=0;row<4;row++)for(int col=0;col<4;col++)for(int i=0;i<6;i++) {
        const int x=col+ix[i],y=row+iy[i];
        const float title=(y<2 && (x==2 || x==3))?26.9f:0.f;
        auto& dst=vertices[first++];dst=source;
        dst.pos[1]=1-2*((th-cx[x]-slide-title)*s-d.viewport.y)/d.viewport.h;
        dst.pos[0]=2*((tw-cy[y]*tw/240.f)*s-d.viewport.x)/d.viewport.w-1;
        dst.tc01[0]=sy[y]/256.f;
        dst.tc01[1]=1.f-sx[x]/512.f;
    }
    d.count=first-d.first;
    return true;
}

// An ability balloon and its caption are separate consecutive draws.
// Fit them as one around the two grids, the charge field and the action
// column. Preserve the balloon's original vertical relation to the actor.
struct BattleCallout {
    float k=1,tx=0,ty=0;
    MapRect box;
    bool pending=false;
    bool handle(DrawRec& d,composition::Page page){
        using Page=composition::Page;
        const bool casting=page==Page::Charge;
        const bool aiming=page==Page::Aiming;
        if(!casting && !aiming && page!=Page::Battle)return false;
        const auto& a=d.layer;
        if(a.perspective)return false;
        float w=a.x1-a.x0,h=a.y1-a.y0;
        if(pending){
            pending=false;
            if(a.hash==0xea9784a49cce8039ULL && a.x0>=box.x0-2 && a.x1<=box.x1+2 &&
               a.y0>=box.y0-2 && a.y1<=box.y1+2){
                move_rect(d,d.first,d.count,k,k,tx,ty);
                return true;
            }
        }
        // While charging, Spin / Connect occupies the upper left and
        // the enemy grid the upper right. Keep the notice between them.
        if(casting && a.hash==0xea9784a49cce8039ULL && a.y0>=-26 && a.y0<12 && a.y1<=26 &&
           w>35 && std::fabs(a.x0+a.x1-428.f)<4.f){
            float s=std::min(1.f,209.f/w);
            move_rect(d,d.first,d.count,s,s,241.f-(a.x0+a.x1)*.5f*s,14.f*(1.f-s));
            return true;
        }
        if(a.hash!=0xc9cf23302b59d8baULL || (d.count!=42 && d.count!=54) ||
           h<35.f || h>66.f || w<70 || w>280 || a.y0<6 || a.y1>169)return false;
        // The small tail can wobble several pixels over a 1/30 s step.
        // Anchor to the row centre rather than a moving edge of the tail.
        const bool front=(a.y0+a.y1)>156.f;
        float left=casting?171.f:(aiming?6.f:(front?81.f:6.f));
        float right=aiming?351.f:(casting && front?422.f:339.f);
        k=std::min(1.f,(right-left)/w);
        // In targeting mode even a short message can hide the crosshair.
        // Anchor the balloon to its actor in the gap between the name
        // plates and the weakness / rank indicators above the cursor.
        if(aiming)k=std::min(k,33.5f/h);
        float x=std::clamp((a.x0+a.x1)*.5f,left+w*k*.5f,std::max(left+w*k*.5f,right-w*k*.5f));
        tx=x-(a.x0+a.x1)*.5f*k;
        ty=aiming?56.5f-(a.y0+a.y1)*.5f*k:(a.y0+a.y1)*.5f*(1.f-k);
        box={a.x0,a.y0,a.x1,a.y1};pending=true;
        move_rect(d,d.first,d.count,k,k,tx,ty);
        return true;
    }
};

// Make room at both flanks of the arena. A wider projection of the
// perspective draws keeps the third fighter visible behind the HUD.
bool battle_layout(DrawRec& d,composition::Page page) {
    using Page=composition::Page;
    if(page==Page::Aiming){
        // Keep the projection used by the game to test a pin hit and all
        // three enemy plates at their true positions. Reserve the strip
        // above the party for the temporary condition and its background.
        const auto& a=d.layer;
        if(a.perspective)return false;
        const float w=a.x1-a.x0;
        if(a.hash==0xc9cf23302b59d8baULL && d.count==6 && a.y1<35 && w>=424){
            move_rect(d,d.first,d.count, .612f,1,152.f,168.f);
            return true;
        }
        if(a.hash==0xea9784a49cce8039ULL && a.y0<10 && a.y1<=26 && w>0 &&
           std::fabs(a.x0+a.x1-428.f)<4.f){
            const float s=std::min(1.f,254.f/w);
            move_rect(d,d.first,d.count,s,s,282.f-(a.x0+a.x1)*.5f*s,168.f+14.f*(1.f-s));
            return true;
        }
        return false;
    }
    const bool ready=page==Page::Ready;
    const bool stock=page==Page::BattleItems;
    if(!ready && !stock && page!=Page::Battle)return false;
    const auto& a=d.layer;
    if(a.perspective) {
        constexpr float zoom=.804f,shift=-3.f;
        for(uint32_t i=d.first;i<d.first+d.count;i++){
            auto p=vertices[i].pos;
            p[1]=p[1]*zoom+(shift/214.f)*p[3];
            p[0]=p[0]*zoom;
        }
        return true;
    }
    if(ready && a.hash==0xc9cf23302b59d8baULL && d.count==6 &&
       a.y0>=156 && a.y1<=182 && a.x0>=30 && a.x1<=140 && a.x1-a.x0>60){
        // Active skills can replace the introductory line while the
        // controls are still live. The icon gets its own space between
        // the stylus hint and the orange button, above the explanation.
        constexpr float k=.84f;
        move_rect(d,d.first,d.count,k,k,110.f-(a.x0+a.x1)*.5f*k,168.f-(a.y0+a.y1)*.5f*k);
        return true;
    }
    if(ready && a.hash==0x7f8bcf8614a9db55ULL && a.y0>=184 && a.y1<=240) {
        const float k=std::min({1.f,405.f/std::max(1.f,a.x1-a.x0),41.f/std::max(1.f,a.y1-a.y0)});
        const float centre=a.y1-a.y0>21.f?215.5f:217.5f;
        move_rect(d,d.first,d.count,k,k,214.f-(a.x0+a.x1)*.5f*k,centre-(a.y0+a.y1)*.5f*k);
        return true;
    }
    if(stock && a.hash && a.x1-a.x0<150) {
        if(a.y0>=115 && a.y1<=168 && a.x0>=0 && a.x1<430){
            int col=(a.x0+a.x1)*.5f<134?0:((a.x0+a.x1)*.5f<279?1:2);
            constexpr float offsets[]={0,145,290};
            move_rect(d,d.first,d.count,1,1,10.f-offsets[col],20.f+col*51.f-125.f);
            return true;
        }
        if(a.y0>=10 && a.y1<=45) {
            move_rect(d,d.first,d.count,1,1,0,-70);
            return true;
        }
    }
    return false;
}

// Fit each local name between the actual game markers and other visible
// labels. The opaque areas are entire sprites (not individual letters).
// Prefer to keep a name beside its building on the same side of the road.
struct MapNames {
    bool whole=false;
    float left=52,right=268,top=43,bottom=194;
    struct Road {uint32_t first;MapRect box;};
    std::vector<Road> roads;
    std::vector<MapRect> taken;
    int anchors=0,labels=0,moved=0,remaining=0;
    static constexpr uint64_t pins=0xa73afb9e2c782c0dULL;

    static constexpr uint64_t focus=0x5d55b5e5044734e3ULL;
    float heroX=160,heroY=120,dx=0,dy=0,ratio=1;
    float questX=-1000,questY=-1000;
    bool clean=false;
    // The target pin is a 14x18 glyph offset from its pulsing ring.
    // The ring diameter changes while its true centre remains fixed.
    static void centre(const composition::Layer& a,float& x,float& y){
        float r=.5f*(a.x1-a.x0);
        x=a.x0+r+(a.count==6?1.f:0.f);
        y=a.y0+(a.count==6?6.f:r);
    }
    void aperture(){
        const composition::Layer *actor=nullptr,*goal=nullptr,*ground=nullptr,*beacon=nullptr;
        DrawRec *frame=nullptr;
        for(auto& d:batch){
            const auto& a=d.layer;
            if(d.color->height!=320 || a.perspective)continue;
            if(a.hash==0xdb1482cb57756bdaULL && a.x0<=1 && a.y0<=1 && a.x1>=319 && a.y1>=239) {
                frame=&d;
                break;
            }
            if(!ground && d.count==6 && a.x1-a.x0>=218 && a.y1-a.y0>=149)ground=&a;
            if(d.count==6 && a.hash==pins && a.x1-a.x0>=14.9f && a.y1-a.y0>=14.9f &&
               a.x1-a.x0<=24 && a.y1-a.y0<=24)actor=&a;
            if(d.count==6 && a.hash==pins && std::fabs(a.x1-a.x0-12.f)<.1f && std::fabs(a.y1-a.y0-16.f)<.1f)
                beacon=&a;
            if(a.hash==focus && a.x1-a.x0<=35 && a.y1-a.y0<=35)goal=&a;
        }
        if(goal)centre(*goal,questX,questY);
        if(!actor || !ground || !frame || frame->color->width!=240 || frame->color->margin)return;
        // The small map scrolls until it reaches the edge of a district.
        // There the PLAYER itself moves away from the aperture centre.
        // Keep the underlying streets, labels and quest marker together.
        heroX=(actor->x0+actor->x1)*.5f;
        heroY=(actor->y0+actor->y1)*.5f;
        if(heroX<0 || heroX>320 || heroY<0 || heroY>240){heroX=160;heroY=120;return;}
        auto follow=[](float requested,float edge,float limit,float crop,float span,float size) {
            // The chosen rectangle must fit the actual texture as well
            // as the display. Keep the existing map centre when possible.
            float lo=1.f-crop,hi=size-1.f-crop-span;
            float first=std::max(lo,edge+1.f-crop),last=std::min(hi,limit-1.f-crop-span);
            float where=std::round(requested);
            if(first<=last)return std::clamp(where,first,last);
            return std::clamp(where,lo,std::max(lo,hi));
        };
        // Widen the crop only if both actual locations cannot fit at
        // normal magnification. This happens, for instance, when a quest
        // changes from the eastern clearing to the western ferry.
        const float width=whole?280.f:222.f,height=whole?187.f:159.f;
        const float originX=whole?19.f:49.f,originY=whole?22.f:38.f;
        float cx=heroX,cy=heroY;
        // Keep a nearby secondary marker (e.g. the wheel) in the crop
        // without pushing it on top of the player. Reserve the complete
        // pulsing circle and the 15px place caption above a destination.
        float lo=heroX-14.f,hi=heroX+14.f;
        if(beacon){
            float cx2=(beacon->x0+beacon->x1)*.5f,cy2=(beacon->y0+beacon->y1)*.5f;
            if(std::fabs(cx2-heroX)<32 && std::fabs(cy2-heroY)<32) {
                lo=std::min(lo,beacon->x0-1.5f);
                hi=std::max(hi,beacon->x1+1.5f);
            }
        }
        if(goal){
            centre(*goal,cx,cy);
            float maxRatio=std::min(318.f/width,238.f/height);
            float extent=std::max(hi,cx+18.f)-std::min(lo,cx-18.f);
            float span=std::max((extent+10.f)/width,(std::fabs(cy-heroY)+60.f)/height);
            ratio=std::clamp(span,1.f,maxRatio);
        }
        right+=width*(ratio-1);
        bottom+=height*(ratio-1);
        float x=(whole?0.f:heroX-160.f)-.5f*width*(ratio-1);
        float y=(whole?0.f:heroY-120.f)-.5f*height*(ratio-1);
        if(goal){
            x=std::clamp(x,cx-right+18.f,cx-left-18.f);
            // A road direction plaque is taller than a normal place
            // name. Reserve its complete box only when it actually sits
            // above this destination (e.g. Northbeech / Police Station).
            float heading=35.5f;
            for(const auto& d:batch){
                if(d.color->height!=320 || d.layer.perspective || d.count%6 ||
                   !map_atlas::local_labels(d.layer.hash))continue;
                for(uint32_t i=d.first;i<d.first+d.count;i+=6){
                    const auto q=map_bounds(d,i,6);
                    if(q.y1<cy+5 && q.y1>cy-49 && q.x0<cx+17 && q.x1>cx-17 && q.y1-q.y0<=31)
                        heading=std::max(heading,q.y1-q.y0+20.5f);
                }
            }
            y=std::clamp(y,cy-bottom+18.f,cy-top-heading);
        }
        x=std::clamp(x,hi-right,lo-left);
        y=std::clamp(y,heroY-bottom+14.f,heroY-top-14.f);
        dx=follow(x,ground->x0,ground->x1,originX,width*ratio,320.f);
        dy=follow(y,ground->y0,ground->y1,originY,height*ratio,240.f);
        left+=dx;right+=dx;top+=dy;bottom+=dy;
        frame->district=clean=true;frame->largeDistrict=whole;
        frame->districtX=dx;frame->districtY=dy;frame->districtRatio=ratio;
    }
    MapRect marker(const composition::Layer& a) const {
        MapRect q{a.x0,a.y0,a.x1,a.y1};
        // The game pins its animated objective arrow to the boundary of
        // a 320x240 aperture. Fit the full rotated icon along that same
        // bearing when the PC map is smaller. Skip the 8px transport dots.
        float cx=(q.x1+q.x0)*.5f,cy=(q.y1+q.y0)*.5f;
        float w=q.x1-q.x0,h=q.y1-q.y0;
        if(w>=11.9f && w<=12.1f && h>=15.9f && h<=16.1f) {
            if(cx<left || cy<top || cx>right || cy>bottom)
                return {q.x0-500.f,q.y0,q.x1-500.f,q.y1};
            const float minX=left+w*.5f,maxX=right-w*.5f;
            const float minY=top+h*.5f,maxY=bottom-h*.5f;
            float x=std::clamp(cx,minX,maxX),y=std::clamp(cy,minY,maxY);
            // The Eyepo icon can be underneath the pulsing objective at
            // the police station. Keep the actual objective fixed. Place
            // the small sign just outside the ring on its original side.
            auto distance=[](float u,float v){return u*u+v*v;};
            constexpr float radius=26.f;
            if(distance(x-questX,y-questY)<radius*radius){
                float best=1.e7f;
                auto test=[&](float a,float b){
                    float px=std::clamp(questX+a,minX,maxX);
                    float py=std::clamp(questY+b,minY,maxY);
                    if(distance(px-questX,py-questY)<radius*radius-.02f)return;
                    float score=distance(px-cx,py-cy);
                    if(score<best)x=px,y=py,best=score;
                };
                float ax=cx-questX,ay=cy-questY;
                float r=std::sqrt(distance(ax,ay));
                if(r>.1f)test(ax*radius/r,ay*radius/r);
                for(float s:{-1.f,1.f}){
                    test(s*radius,0);test(0,s*radius);
                    for(float u:{minX,maxX})if(std::fabs(u-questX)<radius)
                        test(u-questX,s*std::sqrt(radius*radius-(u-questX)*(u-questX)));
                    for(float v:{minY,maxY})if(std::fabs(v-questY)<radius)
                        test(s*std::sqrt(radius*radius-(v-questY)*(v-questY)),v-questY);
                }
            }
            return {x-w*.5f,y-h*.5f,x+w*.5f,y+h*.5f};
        }
        if(w<14.9f || h<14.9f || w>24.f || h>24.f || cx<8 || cx>312 || cy<12 || cy>226)return q;
        float vx=cx-heroX,vy=cy-heroY;
        float xmin=left+2.f+w*.5f,xmax=right-2.f-w*.5f;
        float ymin=top+2.f+h*.5f,ymax=bottom-2.f-h*.5f;
        float s=1.f;
        if(vx>.01f)s=std::min(s,(xmax-heroX)/vx);
        else if(vx<-.01f)s=std::min(s,(xmin-heroX)/vx);
        if(vy>.01f)s=std::min(s,(ymax-heroY)/vy);
        else if(vy<-.01f)s=std::min(s,(ymin-heroY)/vy);
        s=std::max(s,0.f);
        float shiftX=std::clamp(heroX+vx*s,xmin,xmax)-cx;
        float shiftY=std::clamp(heroY+vy*s,ymin,ymax)-cy;
        return {q.x0+shiftX,q.y0+shiftY,q.x1+shiftX,q.y1+shiftY};
    }
    void prepare(composition::Page page){
        whole=page==composition::Page::WorldMap;
        if(!whole && page!=composition::Page::Map)return;
        if(whole)left=22,right=295,top=26,bottom=205;
        aperture();
        // Keep local names tied to their streets. The player, quest rings
        // and moving map pins must not trigger a new label layout.
        if(!whole)return;
        for(auto& d:batch){
            const auto& a=d.layer;
            if(d.color->height!=320 || a.perspective)continue;
            if(a.hash==focus && a.x1-a.x0<=35 && a.y1-a.y0<=35){
                float x,y;
                centre(a,x,y);
                if(x+17>=left && x-17<=right && y+17>=top && y-17<=bottom)
                    taken.push_back({x-17,y-17,x+17,y+17});
                continue;
            }
            if(a.hash!=pins || d.count!=6)continue;
            MapRect q=marker(a);
            float w=q.x1-q.x0,h=q.y1-q.y0;
            if(w<10 || h<10 || w>24 || h>24 || q.x1<left || q.x0>right || q.y1<top || q.y0>bottom)continue;
            taken.push_back(q);
        }
        anchors=int(taken.size());
        // Keep road panels near the exits they point to. They have 26
        // source texels of height and often leave only one viable slot
        // between a small pin and the edge of a busy town map. Reserve
        // these first, even when they are drawn after the buildings.
        for(auto& d:batch){
            const auto& a=d.layer;
            if(d.color->height!=320 || a.perspective || d.count%6 ||
               !map_atlas::local_labels(a.hash))continue;
            for(uint32_t i=d.first;i<d.first+d.count;i+=6) {
                auto q=map_bounds(d,i,6);
                if(q.y1-q.y0<20 || q.x1-q.x0>right-left || q.y1-q.y0>bottom-top)continue;
                float cx=(q.x0+q.x1)*.5f,cy=(q.y0+q.y1)*.5f;
                if(cx<left || cx>right || cy<top || cy>bottom)continue;
                auto placed=fit(q);
                roads.push_back({i,placed});
                taken.push_back(placed);
            }
        }
    }
    static bool touches(MapRect a,MapRect b){
        return a.x0<b.x1+1.4f && b.x0<a.x1+1.4f && a.y0<b.y1+1.4f && b.y0<a.y1+1.4f;
    }
    MapRect fit(MapRect q){
        const float w=q.x1-q.x0,h=q.y1-q.y0;
        float x=std::clamp(q.x0,left,right-w),y=std::clamp(q.y0,top,bottom-h);
        MapRect best{x,y,x+w,y+h};
        ++labels;
        // Only constrain the outer edge to keep the full word readable.
        // On the large map we still separate signs and destination icons.
        if(!whole)return best;
        if(std::none_of(taken.begin(),taken.end(),[&](MapRect t){return touches(t,best);}))return best;
        // A nearby free slot always begins against an edge of an obstacle
        // or the aperture itself. Inspect those positions on both axes.
        float score=1.e7f,reachX=24.f,reachY=28.f;
        auto at=[&](float a,float b){
            float dx=a-x,dy=b-y;
            if(std::fabs(dx)>reachX || std::fabs(dy)>reachY || a<left || a+w>right || b<top || b+h>bottom)return;
            float cost=1.22f*dx*dx+dy*dy;
            if(cost>=score)return;
            MapRect next{a,b,a+w,b+h};
            for(auto t:taken)if(touches(t,next))return;
            best=next;score=cost;
        };
        auto row=[&](float b){
            if(b<top || b+h>bottom || std::fabs(b-y)>reachY)return;
            at(x,b);
            for(auto t:taken)if(b<t.y1+2 && t.y0<b+h+2){
                at(t.x0-2-w,b);
                at(t.x1+2,b);
            }
        };
        auto nearby=[&]{
            row(y);
            for(auto t:taken){
                row(t.y0-h-2);
                row(t.y1+2);
            }
        };
        nearby();
        // On the single transition draw between two scale levels the
        // district can be submitted without its actor and frame. Allow
        // the caption to sit beside the pin until the crop is available.
        if(score==1.e7f) {
            reachX=47.f;
            reachY=40.f;
            nearby();
        }
        if(score==1.e7f) {
            ++remaining;
            static unsigned budget=30;
            if(std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_MAP") && budget) {
                --budget;
                LOG("collision: limites=%.1f,%.1f,%.1f,%.1f q=%.1f,%.1f,%.1f,%.1f",left,top,right,bottom,best.x0,best.y0,best.x1,best.y1);
                for(auto t:taken)if(touches(t,best))LOG("proche: %.1f,%.1f,%.1f,%.1f",t.x0,t.y0,t.x1,t.y1);
            }
        }
        else ++moved;
        return best;
    }
    void report() const {
        static const bool trace=std::getenv("YKW3_TEST_DATA") && std::getenv("YKW3_TEST_MAP");
        if(trace && labels)LOG("cartographie: plan=%d reperes=%d noms=%d ajustes=%d conflits=%d district=%d x=%.1f y=%.1f",int(whole),anchors,labels,moved,remaining,int(clean),dx,dy);
    }
};

void arrange_map_controls(DrawRec& d,composition::Page page,MapNames& names) {
    const auto& a=d.layer;
    // The bouncing page cue protrudes up to 13 texels beyond its
    // 100-high notice. Keep the whole arrow inside the extracted card.
    if(a.hash==0x36de8ba0a39c1b3aULL && d.count==6 && a.x0>=291 && a.x0<=293 &&
       a.x1>=315 && a.x1<=317 && a.y0>=149 && a.y1<=188) {
        move_rect(d,d.first,d.count,1,1,0,-15);
        return;
    }
    const bool whole=page==composition::Page::WorldMap;
    if(!whole && page!=composition::Page::Map)return;
    if(whole) {
        auto pan=composition::map_pan(a);
        if(pan.slot>=0){
            move_rect(d,d.first,d.count,1,1,pan.dx,pan.dy);
            return;
        }
    }
    if(a.hash==MapNames::pins && d.count==6){
        auto q=names.marker(a);
        float dx=q.x0-a.x0,dy=q.y0-a.y0;
        if(dx || dy)move_rect(d,d.first,6,1,1,dx,dy);
        return;
    }
    if(!map_atlas::local_labels(a.hash) || d.count%6)return;
    // The local atlas stores whole place names. If a pan puts the centre
    // outside the aperture let the label leave in one piece. If the centre
    // stays visible, keep the full lettering inside the safe area.
    float left=names.left,right=names.right,top=names.top,bottom=names.bottom;
    for(uint32_t i=d.first;i<d.first+d.count;i+=6) {
        auto q=map_bounds(d,i,6);
        float cx=(q.x0+q.x1)*.5f,cy=(q.y0+q.y1)*.5f;
        if(q.x1-q.x0>right-left || q.y1-q.y0>bottom-top)continue;
        float dx=0,dy=0;
        if(cx<left || cx>right || cy<top || cy>bottom) {
            if(q.x1>=left-3 && q.x0<=right+3 && q.y1>=top-3 && q.y0<=bottom+3)
                dx=-500;
        } else {
            auto road=std::find_if(names.roads.begin(),names.roads.end(),[&](const auto& r){return r.first==i;});
            auto placed=road==names.roads.end()?names.fit(q):road->box;
            if(whole && road==names.roads.end())names.taken.push_back(placed);
            dx=placed.x0-q.x0;
            dy=placed.y0-q.y0;
        }
        if(dx || dy)move_rect(d,i,6,1,1,dx,dy);
    }
}
bool arrange_world(DrawRec& d) {
    const auto hash=d.layer.hash;
    if(hash==0xc55f819da085349cULL && d.count==6 && d.layer.x1-d.layer.x0>=500.f) {
        // Sushi / Tempura. The 512-wide artwork includes the complete
        // characters on both sides. Retain the slide and extend only the
        // unprinted stripes on the outer edges and below their feet.
        const auto src=vertices[d.first];
        const float slide=.5f*(d.layer.x0+d.layer.x1)-214.f;
        constexpr float u[]={.25f,40.f,488.f,511.75f},v[]={.25f,196.f,255.75f};
        constexpr float px[]={0,68.2f,370.6f,428},py[]={0,132.3f,240};
        constexpr int ix[]={0,1,1,0,1,0},iy[]={0,0,1,0,1,1};
        float k=float(d.color->scale),tw=float(d.color->tw)/k,th=float(d.color->th)/k;
        uint32_t first=uint32_t(vertices.size());
        for(int r=0;r<2;r++)for(int col=0;col<3;col++)for(int i=0;i<6;i++) {
            int x=col+ix[i],y=r+iy[i];
            auto p=src;
            p.pos[1]=1-2*((th-px[x]-slide)*k-d.viewport.y)/d.viewport.h;
            p.pos[0]=2*((tw-py[y]*tw/240.f)*k-d.viewport.x)/d.viewport.w-1;
            p.tc01[0]=v[y]/256.f;
            p.tc01[1]=1.f-u[x]/512.f;
            vertices.push_back(p);
        }
        for(unsigned i=0;i<12;i++)tri_ids.push_back(i);
        d.first=first;d.count=36;d.tris=12;
        d.scissor.y=0;d.scissor.h=int(d.color->th);
        return true;
    }
    if(hash==0x6b2d91fafe9fb660ULL && d.count==36) {
        // Keep the chapter boards and their characters together, preserving
        // their original aspect. The game bakes the two episode names in.
        // Leave the two 3DS touch cards at the edges, clear of the drawing.
        for(uint32_t i=d.first;i<d.first+d.count;i+=6){
            auto q=map_bounds(d,i,6);
            if(q.x1-q.x0>480)continue; // full-bleed sky and poster background
            if(q.x0>320 && q.y1<84)move_rect(d,i,6,.93f,1,-1.7f,5.f);
            else if(q.x0<0 && q.x1<90 && q.y1<84)move_rect(d,i,6,.93f,1,18.f,5.f);
            else move_rect(d,i,6,.6875f,.735625f,70.5f,60.f);
        }
        return true;
    }
    if(map_atlas::event_ribbons(hash) && d.layer.x0>=3 && d.layer.x0<=14.5f &&
            d.layer.y0<40 && d.layer.y1<106 && d.count<=72) {
        d.scissor.y=0;d.scissor.h=int(d.color->th);
        move_rect(d,d.first,d.count,1,1,-14,0);
        return true;
    }
    const bool city=map_atlas::world_labels(hash);
    const bool base=map_atlas::world_tiles(hash);
    if(!(city||base||map_atlas::world_marks(hash)) || d.count%6)return false;
    bool usa=hash==0xd82c8ec7069701d9ULL || hash==0x504270295edb41acULL ||
             hash==0x795a8b83bcb46129ULL || hash==0xa8d9c7a63ea6a8d6ULL ||
             hash==0xe89cc89910791213ULL || hash==0x5b88559640469b1aULL;
    const bool spark=hash==0xa743b35789249648ULL || hash==0x6ac406d6eed7c262ULL ||
                     hash==0xdcc0c37fc9828397ULL || hash==0xec601cc8ea275c38ULL;
    d.scissor.y=0;d.scissor.h=int(d.color->th);
    // Keep the entire highlighted neighbourhood in the open right-hand area.
    // The same affine transform applies to its coastline and every pin.
    // The full Northbeech highlight starts farther west (x=45) than
    // Southmond (x=65). Keep both east of the divider. Retain the same
    // geographic midpoint in the right pane and preserve the aspect ratio.
    // Keep the island whole at Northbeech and scroll it cleanly out
    // of view at Southmond. Keep this origin through adjacent batches
    // so the highlighted terrain, the area name and the pin never drift.
    static float bayOrigin=29.2f;
    if(usa && base && d.count==6 && d.layer.x1-d.layer.x0>=405) {
        float north=map_bounds(d,d.first,d.count).y0;
        bayOrigin=std::clamp(29.2f+.3125f*(north+112.f),19.2f,39.2f);
    }
    const float s=spark?.89f:.708f,X=spark?120.5f:156.5f,Y=spark?-1.f:bayOrigin;
    if((usa||spark) && base && d.count==6 && d.layer.x1-d.layer.x0>=405) {
        // A separate matte under the place name and the interactive sheet.
        // This texel is in the solid, unprinted area of the source map.
        auto q=map_bounds(d,d.first,d.count);
        if(q.x1<=q.x0 || q.y1<=q.y0)return false;
        uint32_t first=uint32_t(vertices.size());
        for(uint32_t i=0;i<18;i++){
            GpuVertex copy=vertices[d.first+i%6];
            vertices.push_back(copy);
        }
        for(uint32_t i=0;i<6;i++)tri_ids.push_back(i);
        const float divider=187.f;
        float backScale=(divider+.35f)/(q.x1-q.x0);
        move_rect(d,first,6,backScale,s,-q.x0*backScale,Y);
        for(uint32_t i=first;i<first+6;i++){
            vertices[i].tc01[0]=spark?.205078f:.977f;
            vertices[i].tc01[1]=spark?.227539f:.5f;
        }
        // Trim the unpainted western margin from the city, without
        // rescaling any of the roads differently from the markers.
        float left=q.x0*s+X,right=q.x1*s+X;
        float ratio=std::clamp((divider-left)/(right-left),0.f,1.f);
        float lo=2,hi=-1;
        for(uint32_t i=first+6;i<first+12;i++){
            lo=std::min(lo,vertices[i].tc01[1]);hi=std::max(hi,vertices[i].tc01[1]);
        }
        for(uint32_t i=first+6;i<first+12;i++){
            auto &v=vertices[i];
            if(map_bounds(d,i,1).x0>q.x0+1)continue;
            float other=std::fabs(v.tc01[1]-lo)<.001f?hi:lo;
            v.tc01[1]+=(other-v.tc01[1])*ratio;
        }
        float k=(right-divider)/(q.x1-q.x0);
        move_rect(d,first+6,6,k,s,divider-q.x0*k,Y);
        // Provide a continuous dark ground under the translucent objective
        // text instead of running the column boundary through the sentence.
        const float ax=428.f/(q.x1-q.x0),ay=30.f/(q.y1-q.y0);
        move_rect(d,first+12,6,ax,ay,-q.x0*ax,210.85f-q.y0*ay);
        for(uint32_t i=first+12;i<first+18;i++){
            vertices[i].tc01[0]=spark?.798828f:.549805f;
            vertices[i].tc01[1]=spark?.874023f:.30957f;
        }
        d.first=first;d.count=18;d.tris=6;
        return true;
    }
    for(uint32_t i=d.first;i<d.first+d.count;i+=6){
        auto q=map_bounds(d,i,6);
        bool heading=(city || (spark&&base)) && q.y0<41 && q.y1<=65 && q.x0<35 && q.x1<254;
        if(city && std::getenv("YKW3_TEST_DATA")){
            static int remaining=32;
            if(remaining>0){
                --remaining;
                LOG("carte: %016llx %.1f %.1f %.1f %.1f titre=%d",(unsigned long long)hash,
                    q.x0,q.y0,q.x1,q.y1,int(heading));
            }
        }
        if(heading) {
            if(spark)move_rect(d,i,6,1,1,0,-1.7f);
            else if(usa || q.x0>=12)move_rect(d,i,6,1,1,-14,3);
        }
        else if(usa && city && q.y1-q.y0<20) {
            float cx=(q.x0+q.x1)*.5f,cy=(q.y0+q.y1)*.5f;
            float label=.86f;
            move_rect(d,i,6,label,label,X+cx*(s-label),Y+cy*(s-label));
        }else if(usa || spark)move_rect(d,i,6,s,s,X,Y);
    }
    return true;
}

// The party panel has its own columns, independent of the right-hand apps.
// Detect a real row by its status-card geometry. Keep sliding / hidden pages
// intact. Nameplates, portraits, gauges, digits and ranks use the same move.
struct FriendsLayout {
    static constexpr uint64_t SHEET=0x6d9e9080cac72f84ULL, NUMBERS=0x5338025df192f34eULL;
    bool row=false;
    void prepare(){
        for(const auto& d:batch){
            if(d.color->height!=400 || d.layer.hash!=SHEET || d.count!=150)continue;
            auto r=map_bounds(d,d.first,d.count);
            if(std::abs(r.x1-r.x0-129.f)<.25f && r.y0>=34 && r.y1<=230 &&
               (std::abs(r.x0-23.f)<2.f || std::abs(r.x0-150.f)<2.f || std::abs(r.x0-282.f)<2.f))row=true;
        }
    }
    void align(const DrawRec& d)const{
        const auto& a=d.layer;
        if(!d.count || d.count%6 || a.perspective || !a.hash)return;
        if(a.hash==SHEET && d.count==6 && a.y0>=0 && a.y1<41 && a.x0<36){
            move_rect(d,d.first,6,1,1,-9.f,0.f);
            return;
        }
        if(!row || a.y0<26 || a.y1>220)return;
        // Don't split a single portrait into individually translated pieces.
        auto card=[&](uint32_t p,uint32_t n){
            const auto r=map_bounds(d,p,n);
            const float cx=.5f*(r.x0+r.x1);
            if(r.x1-r.x0>130 || cx<16 || cx>418)return;
            float dx=cx<153.f?-10.f:cx>281.f?6.f:0.f;
            if(dx)move_rect(d,p,n,1,1,dx,0);
        };
        if(a.hash==NUMBERS || (a.hash==SHEET && d.count==18)){
            for(uint32_t p=d.first;p<d.first+d.count;p+=6)card(p,6);
        }else card(d.first,d.count);
    }
};
