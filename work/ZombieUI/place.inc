auto placeClock=[&](uint32_t first,uint32_t count){
            constexpr float k=.85f;
            move_rect(d,first,count,k,k,422.f*(1.f-k),6.f*(1.f-k));
        };
        if(a.zombieDial){
            for(uint32_t i=d.first;i+6<=d.first+d.count;i+=6){
                if(!composition::zombie::dialCell(&vertices[i]))continue;
                const auto cell=map_bounds(d,i,6);
                if(cell.x0>=338 && cell.x1<=431 && cell.y0>=-3 && cell.y1<=79)
                    placeClock(i,6);
            }
        }
        if(!a.perspective && d.count && composition::zombie::objective(a.hash) &&
           a.x0>300 && a.x1<=431 && a.y0>=55 && a.y1<166){
            move_rect(d,d.first,d.count,1,1,-6.f,0.f);
            continue;
        }
        if(!a.perspective && d.count && a.hash==0x3c24a5654947aa87ULL &&
           a.x0>=338 && a.x1<=431 && a.y0>=-3 && a.y1<=79) {
            placeClock(d.first,d.count);
            continue;
        }
        
