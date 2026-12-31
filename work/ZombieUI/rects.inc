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

