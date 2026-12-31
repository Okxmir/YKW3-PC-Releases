// Optional, read-only capture of texture coordinates in 3D test scenes.
// Example: YKW3_PROBE_UV=191,37:191,75. Coordinates use the 428x240 HUD.
// The file records candidate triangles before the depth/alpha tests.
static void probe_uv(const DrawRec& d,const composition::Layer& a) {
    if(!a.hash || !a.perspective || d.color->height!=400 || use_clock%15 || !d.count)return;
    struct Inspect {
        FILE* file=nullptr;
        std::vector<std::pair<int,int>> points;
        Inspect() {
            if(!std::getenv("YKW3_TEST_DATA"))return;
            auto p=std::getenv("YKW3_PROBE_UV");
            while(p && *p && points.size()<16) {
                char* next=nullptr;
                long x=std::strtol(p,&next,10);
                if(next==p || *next!=',' || x<0 || x>=428)return;
                p=next+1;
                long y=std::strtol(p,&next,10);
                if(next==p || (*next && *next!=':') || y<0 || y>=240)return;
                points.emplace_back(int(x),int(y));
                p=*next?next+1:next;
            }
            if(points.empty())return;
#ifdef _WIN32
            file=_wfopen((platform::data_dir()/"releves.tsv").c_str(),L"wb");
#else
            file=std::fopen((platform::data_dir()/"releves.tsv").c_str(),"wb");
#endif
            if(file)std::fputs("frame\thash\tpx\tpy\tx\ty\tw\th\n",file);
        }
        ~Inspect(){if(file)std::fclose(file);}
    };
    static Inspect test;
    if(!test.file)return;
    const float s=float(d.color->scale),tw=float(d.color->tw)/s,th=float(d.color->th)/s;
    for(uint32_t i=d.first;i+2<d.first+d.count;i+=3) {
        float x[3],y[3],inv[3];bool valid=true;
        for(int j=0;j<3;++j) {
            const auto v=vertices[i+j].pos;
            if(v[3]<=1.e-5f){valid=false;break;}
            inv[j]=1.f/v[3];
            x[j]=th-(d.viewport.y+d.viewport.h*(1-v[1]*inv[j])*.5f)/s;
            y[j]=(tw-(d.viewport.x+d.viewport.w*(1+v[0]*inv[j])*.5f)/s)*240.f/tw;
        }
        if(!valid)continue;
        float det=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2]);
        if(std::fabs(det)<.01f)continue;
        for(auto point:test.points){
            float px=float(point.first),py=float(point.second);
            float r0=((y[1]-y[2])*(px-x[2])+(x[2]-x[1])*(py-y[2]))/det;
            float r1=((y[2]-y[0])*(px-x[2])+(x[0]-x[2])*(py-y[2]))/det;
            float r2=1.f-r0-r1;
            if(std::min({r0,r1,r2})<-.00001f)continue;
            r0*=inv[0];r1*=inv[1];r2*=inv[2];
            const float total=r0+r1+r2;
            if(!(total>0))continue;
            auto uv=[&](size_t k){return (r0*vertices[i].tc01[k]+r1*vertices[i+1].tc01[k]+r2*vertices[i+2].tc01[k])/total;};
            std::fprintf(test.file,"%llu\t%016llx\t%d\t%d\t%.2f\t%.2f\t%u\t%u\n",
                (unsigned long long)use_clock,(unsigned long long)a.hash,point.first,point.second,
                (1-uv(1))*a.height,uv(0)*a.width,unsigned(a.height),unsigned(a.width));
        }
    }
    std::fflush(test.file);
}

// Rectangle inventory for the HD UI tests. This is intentionally limited
// to ortho sprites and to a private per-run profile.
static void probe_cells(const DrawRec& d,const composition::Layer& a) {
    if(!a.hash || a.perspective || !d.count || d.count%6 || use_clock%9 || !a.height || !a.width)return;
    struct Notebook {
        FILE* file=nullptr;
        Notebook(){
            if(!std::getenv("YKW3_TEST_DATA") || !std::getenv("YKW3_TEST_RECTS"))return;
#ifdef _WIN32
            file=_wfopen((platform::data_dir()/"cellules.tsv").c_str(),L"wb");
#else
            file=std::fopen((platform::data_dir()/"cellules.tsv").c_str(),"wb");
#endif
            if(file)std::fputs("frame\tlcd\thash\tindex\tn\tx\ty\tw\th\tu\tv\ta\tb\topacity\n",file);
        }
        ~Notebook(){if(file)std::fclose(file);}
    };
    static Notebook book;
    if(!book.file)return;
    if(a.hash==0xea9784a49cce8039ULL || a.hash==0x7f8bcf8614a9db55ULL)return;
    const float s=float(d.color->scale),tw=float(d.color->tw)/s,th=float(d.color->th)/s;
    for(uint32_t i=d.first;i<d.first+d.count;i+=6) {
        float x0=1.e7f,y0=x0,x1=-x0,y1=x1,u0=x0,v0=x0,u1=x1,v1=x1;
        for(uint32_t k=i;k<i+6;k++){
            const auto v=vertices[k].pos;
            float x=th-(d.viewport.y+d.viewport.h*(1-v[1])*.5f)/s;
            float y=(tw-(d.viewport.x+d.viewport.w*(1+v[0])*.5f)/s)*240.f/tw;
            float u=(1-vertices[k].tc01[1])*a.height;
            float b=vertices[k].tc01[0]*a.width;
            x0=std::min(x,x0);x1=std::max(x,x1);
            y0=std::min(y,y0);y1=std::max(y,y1);
            u0=std::min(u,u0);u1=std::max(u,u1);
            v0=std::min(b,v0);v1=std::max(b,v1);
        }
        std::fprintf(book.file,"%llu\t%u\t%016llx\t%u\t%u\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\n",
            (unsigned long long)use_clock,unsigned(d.color->height),(unsigned long long)a.hash,
            unsigned((i-d.first)/6),unsigned(d.count/6),x0,y0,x1-x0,y1-y0,u0,v0,u1-u0,v1-v0,a.alpha);
    }
}
