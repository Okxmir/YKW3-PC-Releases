a.zombieDial=false;
        if(cur.color->height==400 && composition::zombie::dialSheet(a) && cur.count%6==0){
            for(uint32_t i=cur.first;i<cur.first+cur.count;i+=6){
                if(composition::zombie::dialCell(&vertices[i])){a.zombieDial=true;break;}
            }
        }
        
