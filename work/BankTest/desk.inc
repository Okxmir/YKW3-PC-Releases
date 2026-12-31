#include <filesystem>
#include <fstream>
#include <mutex>
#include "desk.h"
namespace gift{
namespace fs=std::filesystem;
static fs::path ledger,save;
static fs::file_time_type stamp;
static bool changed=false,active=false;static std::atomic_bool ready=false;
static int used[175]{};
static std::mutex guard;
void init(){
 const char* data=std::getenv("YKW3_TEST_DATA");
 const char* title=std::getenv("YKW3_GIFT_TITLE");if(!data||!title)return;
 save=fs::path(data)/"games"/title/"save/game1.yw";
 ledger=fs::path(data)/"guichet-slot1.dat";
 if(!fs::exists(save))return;
 stamp=fs::last_write_time(save);
 std::ifstream f("gifts.dat",std::ios::binary);
 if(!f.read((char*)list,sizeof(list)))return;
 if(fs::exists(ledger)){
    std::ifstream state(ledger,std::ios::binary);if(!state.read((char*)used,sizeof(used)))return;
 }
 for(int i=0;i<175;i++){
    auto& g=list[i];
    if(!g.id||g.source>1||g.stock>3000||g.name[95]||used[i]<0||used[i]>int(g.stock)||!(g.quantity==1||g.quantity==10))return;
 }
 ready=true;LOG("banque: liste du jeu, %s",title);
}
void persist(){
 std::lock_guard lk(guard);
 if(!ready)return;
 std::error_code ec;
 auto t=fs::last_write_time(save,ec);if(ec||t==stamp)return;
 if(fs::file_size(save,ec)<100000||ec)return;
 if(!changed){stamp=t;return;}
 auto tmp=ledger;tmp+=L".tmp";
 std::ofstream out(tmp,std::ios::binary|std::ios::trunc);
 out.write((char*)used,sizeof(used));out.close();
 if(out && MoveFileExW(tmp.c_str(),ledger.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)){
    stamp=t;changed=false;LOG("banque: stock sauvegarde");
 }else LOG("banque: erreur ecriture stock");
}
#include "inventory.inc"
static int action(Ctx* c,int cmd){
 if(cmd>=0x1000000 && cmd<0x2000000){ icons.store(cmd&0xffffff);return 1;}
 if(cmd==501){active=ready.load();showing=active;LOG("banque: debut");return active;}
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
