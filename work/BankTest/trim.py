from pathlib import Path
p=Path('native.h');s=p.read_text()
if 'showing' not in s:p.write_text(s+'\nnamespace gift {inline std::atomic_bool showing{false};}\n')
p=Path('native_test.inc');s=p.read_text().replace('active=ready;','active=ready;showing=active;').replace('active=false;LOG','active=false;showing=false;LOG');p.write_text(s)
s=Path('../Release132/fusion.cpp').read_text(encoding="utf8")
s='#include "native.h"\n'+s.replace('item("reponse",s,{cx-s.w*k*.5f,topY,s.w*k,s.h*k});','''if(gift::showing){
                    // Ignore the edge of the exploration HUD outside native dialogue buttons.
                    const float h=s.h-1;
                    Box row{19,s.y+.5f,284,h};
                    if(s.x>19){row.y-=4;row.h+=4;}
                    item("reponse",row,{cx-.5f*row.w*k,topY+(row.y-s.y)*k,row.w*k,row.h*k},true,8);
                }else item("reponse",s,{cx-s.w*k*.5f,topY,s.w*k,s.h*k});''')
assert 'gift::showing' in s
Path('fn.cpp').write_text(s,encoding='utf8')
p=Path('BuildN.ps1')
s=p.read_text()
s=s.replace('@($base[0..2];',"""$fc=$base[5].Replace($source,$here).Replace(" -c "," -I$source -c ").Replace('fusion.cpp','fn.cpp')
$link=$link.Replace("$source\\Stage.obj","$here\\Stage.obj")
@($base[0..2];$fc;$base[4];""")
Path('Compile.ps1').write_text(s)

