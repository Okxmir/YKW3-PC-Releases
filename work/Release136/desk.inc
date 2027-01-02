#include <filesystem>
#include <fstream>
#include <mutex>
#include "desk.h"
namespace gift{
namespace fs=std::filesystem;
static fs::path ledger,save;
static int page=-1,focus=0;
static bool changed=false,active=false;static std::atomic_bool ready=false;
static int used[175]{};
static std::mutex guard;
void load_slot(const fs::path& path){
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
 for(int i=0;i<175;i++){
    auto& g=list[i];
    if(!g.id||g.source>1||g.stock>3000||g.name[95]||used[i]<0||used[i]>int(g.stock)||!(g.quantity==1||g.quantity==10))return;
 }
 ready=true;LOG("banque: liste du jeu, %s",name.c_str());
}
void persist(const fs::path& path){
 std::lock_guard lk(guard);
 if(!ready||save!=path||!changed)return;
 std::error_code ec;
 if(fs::file_size(save,ec)<100000||ec)return;
 auto tmp=ledger;tmp+=L".tmp";
 std::ofstream out(tmp,std::ios::binary|std::ios::trunc);
 out.write((char*)used,sizeof(used));out.close();
#ifdef _WIN32
 if(out && MoveFileExW(tmp.c_str(),ledger.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)){
#else
 if(out)fs::rename(tmp,ledger,ec);
 if(out && !ec){
#endif
    changed=false;LOG("banque: stock sauvegarde");
 }else LOG("banque: erreur ecriture stock");
}
#include "inventory.inc"
static int action(Ctx* c,int cmd){
 if(cmd>=600&&cmd<700){
    if(page!=cmd)focus=0;
    page=cmd;return focus;
 }
 if(cmd>=0x1000000 && cmd<0x2000000){ icons.store(cmd&0xffffff);return 1;}
 if(cmd==501){page=-1;focus=0;active=ready.load();showing=active;LOG("banque: debut");return active;}
 if(cmd==502){icons=0;active=false;showing=false;LOG("banque: fin");return 0;}
 bool give=cmd>=200;
 int idx=cmd-(give?200:0);
 if(!active||idx<0||idx>=175)return 2;
 const auto& g=list[idx];int left=0,which=-1;
 for(int i=0;i<175;i++)if(list[i].id==g.id&&list[i].quantity==g.quantity){
  left+=int(list[i].stock)-used[i];
  if(which<0&&int(list[i].stock)>used[i])which=i;
 }
 if(!give){LOG("banque: offre %d reste %d",idx,left);return left;}
 for(int i=0;i<3;i++)if(((icons.load()>>(8*i))&255U)==idx+1)focus=i;
 if(which<0){LOG("banque: epuise");return 1;}
 auto before=quantity(*c,g);
 if(call(*c,0x74d044,g.id,g.quantity,0)!=1){LOG("banque: plein");return 2;}
 auto ticket=call(*c,0x74d9cc,g.id,g.quantity,0);
 auto after=quantity(*c,g);
 LOG("banque: retrait %d %d -> %d, ticket %u",idx,before,after,ticket);
 if(!ticket || (before>=0 && before==after))return 2;
 {std::lock_guard lk(guard);used[which]++;changed=true;}
 return 0;
}
static bool event(Ctx* c,uint32_t target){
 if(target!=0x53b558||c->r[3]!=2||c->r[2]<=0x08000000||c->r[2]>=0x18000000||!mem::is_committed(c->r[2]+12)||rd32(c->r[2]+4)!=0x424e4b32)return false;
 c->r[1]=action(c,int(rd32(c->r[2]+12)));
 kernel::lookup(0x115230)(c);c->r[0]=1;return true;
}
}
