from pathlib import Path
src=Path('../SingleROM/Host/runtime/src')
def put(name,s):Path(name).write_text(s,encoding="utf8")
def read(name):return (src/name).read_text(encoding="utf8")
s=read('mods.cpp').replace('namespace mods {','#include "mount.inc"\nnamespace mods {',1)
i=s.index('    if (!enabled.empty()) LOG')
put('mods.cpp',s[:i]+'''    gift::installed=gift::mount(dump,program_id);
    LOG("banque: scripts %s",gift::installed ? "4/4":"non appliques");
'''+s[i:])
s=read('dump.cpp').replace('if (file_data_offset_ + data >= original_size_)','if (!gift::readingDesk && file_data_offset_ + data >= original_size_)')
s=s.replace('            read_at(romfs_offset_ + p.original_offset + from, dst, len);','''            const auto abs=p.original_offset+from;
            if(abs<original_size_)read_at(romfs_offset_+abs,dst,len);
            else {
                // A virtual archive can build on an earlier mod (e.g. Inferno).
                // We already hold read_lock_. Only follow strictly older ranges.
                bool found=false;
                for(auto& prev:replacements_){
                    if(prev.start>=r.start)break;
                    if(abs>=prev.start && abs-prev.start<prev.size && len<=prev.size-(abs-prev.start)){
                        read_replacement(prev,abs-prev.start,dst,len);
                        found=true;break;
                    }
                }
                if(!found)std::memset(dst,0,len);
            }''')
put('dump.cpp','#include "desk.h"\n'+s)
s=read('hle/fs.cpp').replace('int open_links = 1;', 'int open_links = 1;\n    bool gameWrite=false;')
s=s.replace('if (shared && --shared->open_links <= 0) shared->stream.close();','''if (shared && --shared->open_links <= 0) {
            shared->stream.close();
            if(shared->gameWrite && !shared->stream.fail())gift::persist(shared->path);
        }''')
s=s.replace('got = uint64_t(shared->stream.gcount());','''got = uint64_t(shared->stream.gcount());
                if (got && offset+got>4096 && gift::installed)gift::load_slot(shared->path);''')
s=s.replace('if (req.arg(3) & 1) shared->stream.flush();','''if (req.arg(3) & 1) shared->stream.flush();
            if(len && offset+len>4096 && shared->stream && gift::installed)shared->gameWrite=true;''')
put('fs.cpp','#include "desk.h"\n'+s)
s=Path('../BankTest/desk.inc').read_text(encoding='utf8')
s=s.replace('static fs::file_time_type stamp;','static int page=-1,focus=0;')
s=s[:s.index('void init()')]+'''void load_slot(const fs::path& path){
 const auto name=path.filename().string();
 if((name!="game1.yw" && name!="game2.yw" && name!="game3.yw") || path.parent_path().filename()!="save")return;
 std::lock_guard lk(guard);
 ready=false;active=false;showing=false;icons=0;changed=false;
 save=path;
 ledger=path.parent_path().parent_path()/("guichet-slot"+name.substr(4,1)+".dat");
 std::fill_n(used,175,0);
 std::error_code ec;
 if(fs::exists(ledger,ec)){
    std::ifstream state(ledger,std::ios::binary);
    if(!state.read((char*)used,sizeof(used)))return;
 }
 if(ec)return;
'''+s[s.index(' for(int i=0;i<175;i++){'):]
s=s.replace('",title);','",name.c_str());')
s=s[:s.index('void persist()')]+'''void persist(const fs::path& path){
 std::lock_guard lk(guard);
 if(!ready||save!=path||!changed)return;
 std::error_code ec;
 if(fs::file_size(save,ec)<100000||ec)return;
'''+s[s.index(' auto tmp=ledger;'):]
s=s.replace('stamp=t;changed=false','changed=false').replace('static int action(Ctx* c,int cmd){','''static int action(Ctx* c,int cmd){
 if(cmd>=600&&cmd<700){
    if(page!=cmd)focus=0;
    page=cmd;return focus;
 }''').replace('if(cmd==501){','if(cmd==501){page=-1;focus=0;').replace('if(which<0){','''for(int i=0;i<3;i++)if(((icons.load()>>(8*i))&255U)==idx+1)focus=i;
 if(which<0){''')
put('desk.inc',s)

