#include "shop.h"
#include "log.h"
#include <windows.h>
#include <objidl.h>
#include <gdiplus.h>
#include <algorithm>
#include <array>
#include <string>
#include <vector>
#include <fstream>
#include <filesystem>
#include <cmath>
namespace gift{
using namespace Gdiplus;
using std::wstring;
namespace fs=std::filesystem;
static fs::path ledger,save;
static fs::file_time_type stamp;
static int page=0,tab=0,sel=0,waiting=-1;
static bool dirty=true,changed=false;
static int used[175]{};
static std::vector<int> rows;
static wstring message;
static Uint64 expires=0,checkAt=0,opened=0;
static Bitmap* atlas;
static wstring title(int i){
    wchar_t text[100]={};MultiByteToWideChar(CP_UTF8,0,list[i].name,-1,text,99);return text;
}
static void notify(wstring s,int ms=2300){message=s;expires=SDL_GetTicks()+ms;dirty=true;}
static int pages(){return (int(rows.size())+7)/8;}
static int paired[175];
static int stock(int i){
    int n=int(list[i].stock)-used[i];
    int q=paired[i];
    return n+((!tab && q>=0)?int(list[q].stock)-used[q]:0);
}
static void filter(int n){
 tab=(n+3)%3;page=sel=0;message.clear();rows.clear();
 for(int i=0;i<175;i++){
    paired[i]=-1;
    if(!tab && i+1<175 && list[i].id==list[i+1].id && list[i].quantity==list[i+1].quantity){
        paired[i]=i+1;rows.push_back(i);++i;paired[i]=-1;continue;
    }
    if(!tab||int(list[i].source)==tab-1)rows.push_back(i);
 }
 dirty=true;
}
void init(){
 const char* data=std::getenv("YKW3_TEST_DATA");
 if(!data||!std::getenv("YKW3_BANQUE_FR"))return;
 save=fs::path(data)/"games/00040000001d6900/save/game1.yw";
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
    if(!g.id||g.x>=32||g.y>=32||g.source>1||g.stock>3000||g.name[95]||used[i]<0||used[i]>int(g.stock)||!(g.quantity==1||g.quantity==10))return;
 }
 ULONG_PTR token;GdiplusStartupInput input;
 if(GdiplusStartup(&token,&input,nullptr)!=Ok)return;
 atlas=Bitmap::FromFile(L"original.png");
 if(!atlas||atlas->GetWidth()!=1024||atlas->GetHeight()!=1024)return;
 installed=true;LOG("banque: catalogue FR, 175 offres, emplacement 1");
}
static void persist(){
 // Record a withdrawal only when this isolated slot has actually been saved.
 std::error_code ec;
 auto t=fs::last_write_time(save,ec);if(ec||t==stamp)return;
 if(fs::file_size(save,ec)<100000||ec)return;
 if(!changed){stamp=t;return;}
 auto tmp=ledger;tmp+=L".tmp";
 std::ofstream out(tmp,std::ios::binary|std::ios::trunc);
 out.write((char*)used,sizeof(used));out.close();
 if(out && MoveFileExW(tmp.c_str(),ledger.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)){
    stamp=t;changed=false;LOG("banque: stock sauvegarde");
 }else LOG("banque: erreur d'ecriture du stock");
}
void tick(bool key,bool field,bool click,float mx,float my,int keys){
 static bool prior=false,down=false,was=false;
 static int prev=0;static float oldx=-1,oldy=-1;
 const auto now=SDL_GetTicks();
 bool press=click&&!down, hot=key&&!prior,move=mx!=oldx||my!=oldy;
 oldx=mx;oldy=my;down=click;prior=key;int edge=keys&~prev;prev=keys;
 if(now>checkAt){checkAt=now+125;persist();}
 if(panel==0 && hot && field && now>quiet)panel=1;
 if(panel==1&&!field && waiting==-1 && now-opened>450){panel=0;quiet=now+200;}
 if(panel<=0){was=false;return;}
 if(!was){
    was=true;opened=now;message.clear();filter(panel>=10?panel-10:0);
    quiet=now+180;LOG("banque: ouverture %d",int(panel));return;
 }
 if(!message.empty()&&now>expires){message.clear();dirty=true;}
 if(waiting!=-1){
    int result=answer.exchange(0);
    if(!result)return;
    const auto& g=list[waiting];
    if(result==1){
        used[waiting]++;changed=true;
        notify(L"+ "+std::to_wstring(g.quantity)+L"   "+title(waiting)+L"   •   Dans le sac",2700);
        LOG("banque: retrait %d reste %d",waiting,int(g.stock)-used[waiting]);
    }else notify(result==-2?L"Le sac ne peut pas contenir cet objet.":L"Retrait impossible. Stock inchangé.");
    waiting=-1;return;
 }
 if(now-opened<200)return;
 if((edge&2)||hot||(press&&my>637&&mx<216)){
    panel=panel>=10?-1:0;was=false;quiet=now+280;return;
 }
 if(edge&256){filter(tab+1);return;}
 if(press&&my>=86&&my<152&&mx>42&&mx<740){filter(mx<194?0:mx<426?1:2);return;}
 int delta=0;
 if((edge&64)||(press&&my>=86&&my<152&&mx>948&&mx<1020))delta=-1;
 if((edge&128)||(press&&my>=86&&my<152&&mx>1164&&mx<1248))delta=1;
 if(delta){message.clear();page=(page+pages()+delta)%pages();sel=0;dirty=true;return;}
 int count=std::min(8,int(rows.size())-8*page);
 int target=sel;
 if(edge&4)target-=1;if(edge&8)target+=1;
 if(edge&16)target-=2;if(edge&32)target+=2;
 if(target>=count){page=(page+1)%pages();target=sel%2;count=std::min(8,int(rows.size())-8*page);dirty=true;}
 if(target<0){page=(page+pages()-1)%pages();count=std::min(8,int(rows.size())-8*page);target=count-2+sel%2;dirty=true;}
 bool take=(edge&1)||(press&&my>637&&mx>1040);
 if(move||press)for(int j=0;j<count;j++){
    int x=44+(j%2)*606,y=166+(j/2)*113;
    if(mx>=x&&mx<x+586&&my>=y&&my<y+100){target=j;take|=press;}
 }
 target=std::clamp(target,0,count-1);if(target!=sel){sel=target;dirty=true;}
 if(take){
    int n=rows[page*8+sel];
    if(!tab && paired[n]>=0 && used[n]>=int(list[n].stock))n=paired[n];
    if(used[n]>=int(list[n].stock)){notify(L"Tous les retraits ont déjà été effectués.");return;}
    persist();waiting=n;dirty=true;answer=0;pending=n;
 }
}

static constexpr DWORD ink=0xff252035,white=0xffffffff;
static void roundBox(Graphics& g,int x,int y,int w,int h,int radius,DWORD top,DWORD low=0){
 GraphicsPath p;int r=std::min({w,h,radius*2});
 p.AddArc(x,y,r,r,180,90);p.AddArc(x+w-r,y,r,r,270,90);p.AddArc(x+w-r,y+h-r,r,r,0,90);p.AddArc(x,y+h-r,r,r,90,90);p.CloseFigure();
 LinearGradientBrush brush(Point(x,y-1),Point(x,y+h+1),Color(top),Color(low?low:top));
 g.FillPath(&brush,&p);
}
static void circle(Graphics& g,int x,int y,int d,DWORD color){
 SolidBrush b{Color(color)};g.FillEllipse(&b,x,y,d,d);
}
static void label(Graphics&g,wstring s,int x,int y,int w,int h,int sz,DWORD c=ink,bool center=false,int outline=0){
 FontFamily family(L"Segoe UI");
 StringFormat fmt;fmt.SetAlignment(center?StringAlignmentCenter:StringAlignmentNear);fmt.SetLineAlignment(StringAlignmentCenter);
 fmt.SetFormatFlags(StringFormatFlagsNoWrap|StringFormatFlagsNoClip);
 GraphicsPath path;
 for(;sz>=10;--sz){
    path.Reset();path.AddString(s.c_str(),-1,&family,FontStyleBold,float(sz),RectF(float(x)-(center?float(1300-w)*.5f:0.f),float(y),1300.f,float(h)),&fmt);
    RectF bb;path.GetBounds(&bb);if(bb.Width<=w-6)break;
 }
 if(outline){Pen stroke{Color(white),REAL(outline)};stroke.SetLineJoin(LineJoinRound);g.DrawPath(&stroke,&path);}
 SolidBrush brush{Color(c)};g.FillPath(&brush,&path);
}
static void star(Graphics&g,int cx,int cy,int r,DWORD color){
 PointF a[10];for(int j=0;j<10;j++){float t=j*.628319f,rad=j%2?r*.48f:float(r);a[j]={cx+rad*std::sin(t),cy-rad*std::cos(t)};}
 SolidBrush br{Color(color)};g.FillPolygon(&br,a,10);
}
static void render(Graphics&g){
 g.SetSmoothingMode(SmoothingModeAntiAlias);
 LinearGradientBrush bg(Point(0,0),Point(0,720),Color(0xff79d3f0),Color(0xff7774d5));
 g.FillRectangle(&bg,0,0,1280,720);
 for(int y=0;y<780;y+=65)for(int x=-5+(y/65%2)*38;x<1340;x+=76){
    if((x+y)%3)star(g,x,y,18,0x24ffffff);else circle(g,x,y,13,0x23063880);
 }
 roundBox(g,-50,0,1400,83,1,0xff2e2034,0xff201c2b);
 LinearGradientBrush ribbon(Point(0,0),Point(790,0),Color(0xffdb0061),Color(0x00db0061));
 g.FillRectangle(&ribbon,0,0,790,78);
 for(int i=0;i<34;i++)for(int j=0;j<4;j++)circle(g,328+i*14+(j%2)*7,4+j*19,11-i/4,0x330f1126);
 // Parcel emblem, drawn at the same scale as the original circular command badges.
 circle(g,38,5,69,white);circle(g,42,9,61,0xffffbd1c);
 roundBox(g,54,31,37,28,5,0xffda1859);roundBox(g,51,28,43,9,3,0xffff4e55);
 roundBox(g,69,28,7,31,1,0xfffff09b);Pen band(Color(white),3.f);g.DrawEllipse(&band,60,19,12,10);g.DrawEllipse(&band,73,19,12,10);
 label(g,L"Guichet cadeaux",119,-3,536,81,48,ink,false,8);
 label(g,L"BANQUE YO-KAI",897,0,333,77,27,0xffffda54,true);
 for(int i=0;i<3;i++){
    int x[]={44,199,425},w[]={146,217,298};bool on=i==tab;
    roundBox(g,x[i],98,w[i],52,24,0xff294169);
    roundBox(g,x[i],94,w[i],51,24,on?0xffffef86:0xffe6f9ff,on?0xffffb922:0xffacd6f5);
    label(g,i==0?L"Tous":i==1?L"QR codes":L"Mots de passe",x[i],92,w[i],51,27,on?0xff542e17:0xff27365d,true);
 }
 roundBox(g,960,94,276,54,27,0xff273965);
 for(int i=0;i<2;i++){
    int x=967+i*222;circle(g,x,100,42,white);label(g,i?L"›":L"‹",x,91,42,53,43,0xff30385d,true);
 }
 label(g,std::to_wstring(page+1)+L" / "+std::to_wstring(pages()),1015,94,166,50,27,white,true);
 g.SetInterpolationMode(InterpolationModeHighQualityBicubic);
 g.SetPixelOffsetMode(PixelOffsetModeHalf);
 for(int j=0;j<8&&page*8+j<int(rows.size());j++){
    int idx=rows[page*8+j],x=44+(j%2)*606,y=166+(j/2)*113;
    const auto& it=list[idx];int left=stock(idx);bool active=j==sel;
    roundBox(g,x,y+5,586,99,29,0x66312161);
    roundBox(g,x,y,586,99,29,active?0xffed6805:0xff5165a0);
    int pad=active?5:2;
    roundBox(g,x+pad,y+pad,586-2*pad,99-2*pad,29-pad,!left?0xffe1e6ed:active?0xfffffac2:0xffffffff,!left?0xffbdcad8:active?0xffffcf48:0xffe7f6ff);
    circle(g,x+13,y+9,81,active?0xffff9a15:0xffb3d3f0);circle(g,x+16,y+12,75,0xfffffdf4);
    g.DrawImage(atlas,Rect(x+20,y+16,67,67),int(it.x)*32,int(it.y)*32,32,32,UnitPixel);
    label(g,title(idx),x+103,y+6,310,47,30,left?ink:0xff566176);
    wstring src=(!tab&&paired[idx]>=0)?L"QR code + mot de passe":it.source?L"Mot de passe":L"QR code";if(it.quantity>1)src+=L"   × "+std::to_wstring(it.quantity);
    label(g,src,x+105,y+49,293,37,21,active&&left?0xff865021:0xff486489);
    label(g,L"Stock",x+410,y+9,99,31,18,0xff394663,true);
    label(g,std::to_wstring(left),x+409,y+33,101,52,36,!left?0xff727a8b:0xff193159,true);
    circle(g,x+518,y+26,49,!left?0xff8d9aae:0xffa41b4c);circle(g,x+518,y+22,49,!left?0xffacb7c1:0xfff23e62);
    label(g,left?L"+":L"–",x+518,y+14,49,56,41,white,true);
 }
 roundBox(g,-8,632,1296,113,15,0xff211d32);
 for(int i=0;i<2;i++){
    int x=i?1042:35;int width=i?205:184;
    roundBox(g,x,649,width,60,29,i?0xff9a1338:0xffa35517);
    roundBox(g,x,644,width,59,29,i?0xffff9691:0xffffe778,i?0xfff14365:0xffffac37);
    circle(g,x+9,653,41,i?0xffa51332:0xffa25a0e);
    label(g,i?L"A":L"B",x+9,650,41,43,28,white,true);
    label(g,i?L"Retirer":L"Retour",x+52,643,width-66,56,30,ink,true,5);
 }
 label(g,message.empty()?L"Choisis un cadeau pour le recevoir dans ton sac.":message,235,635,790,74,26,message.empty()?white:0xffffda58,true);
}
void paint(SDL_Renderer*r,float w,float h){
 if(panel<=0||!installed)return;
 static SDL_Texture* image=nullptr;
 if(dirty||!image){
    if(!image){image=SDL_CreateTexture(r,SDL_PIXELFORMAT_BGRA32,SDL_TEXTUREACCESS_STATIC,1280,720);if(!image)return;}
    Bitmap bmp(1280,720,PixelFormat32bppARGB);
    {Graphics g(&bmp);render(g);}
    BitmapData pixels{};Rect box(0,0,1280,720);
    if(bmp.LockBits(&box,ImageLockModeRead,PixelFormat32bppARGB,&pixels)==Ok){
        SDL_UpdateTexture(image,nullptr,pixels.Scan0,pixels.Stride);bmp.UnlockBits(&pixels);
        dirty=false;
    }
 }
 SDL_FRect dst{0,0,w,h};SDL_RenderTexture(r,image,nullptr,&dst);
}
}


