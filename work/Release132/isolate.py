from pathlib import Path
import difflib
src=Path('../Perf131')
def rd(p):return Path(p).read_text(encoding='utf8')
orig=rd('../Release126/gpu.cpp'); trial=rd(src/'Multi/gpu.cpp')
a=orig.index('void end_draw() {'); b=orig.index('        // Park the spell label',a)
c=trial.index('// Coach and GO are 3D draws'); d=trial.index('        // Park the spell label',c)
g=orig[:a]+trial[c:d]+orig[b:]
with open('blasters.diff','w',encoding='utf8') as diff:
 for name,v,s in [('gpu.cpp',126,g),('sdl.cpp',129,rd(src/'Turn/sdl.cpp')),('fusion.cpp',130,rd(src/'Multi/fusion.cpp'))]:
  source=f'../Release{v}/{name}'
  Path(name).write_text(s,encoding='utf8')
  diff.writelines(difflib.unified_diff(rd(source).splitlines(True),s.splitlines(True),source,name))
