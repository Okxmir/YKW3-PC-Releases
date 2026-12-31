#define NOMINMAX
#include <windows.h>
#include <vector>
#include <fstream>
#include <sstream>
#include <iostream>
#include <algorithm>
#include <array>
#include <cmath>
using namespace std;
struct P {unsigned char r,g,b,a;};
int main(){
 auto lib=LoadLibraryA("../Kit/Builder/codec.dll");
 auto decode=(int(*)(void*,size_t,unsigned,unsigned,unsigned,void*))GetProcAddress(lib,"rgba8");
 if(!decode)return 2;
 ifstream table("../../analyses/textures.tsv"),db("../../tuiles.bin",ios::binary);
 string line;getline(table,line);
 vector<P> pix,out;vector<char>raw;int found=0;
 while(getline(table,line)){
  istringstream row(line);string h,fmt,cat,lang,key;int w,t,f,sz,count,level;long long start;
  if(!(row>>h>>w>>t>>f>>fmt>>cat>>start>>sz>>count>>level>>lang>>key))continue;
  if(level || w<32||t<32||w>1024||t>1024||key.find("data/menu/")!=0||cat=="medailles"||key.find("/face_icon/")!=string::npos)continue;
  raw.resize(sz);pix.resize(w*t);db.seekg(start);db.read(raw.data(),sz);
  if(!decode(raw.data(),sz,w,t,f,pix.data()))continue;
  out.resize(w*t);
  for(int y=0;y<t;y++)for(int x=0;x<w;x++)out[y*w+x]=pix[(y/8*8+x%8)*w+x/8*8+y%8];
  bool certain=key.find("yw_link")!=string::npos||key.find("mm_icon.xa/004")!=string::npos||key.find("mm_icon_en.xa/004")!=string::npos;
  // Look for a watch with green across the top and pink, purple and blue in order.
  int best=0,bx=0,by=0,br=0;
  auto sample=[&](int x,int y){return out[y*w+x];};
  for(int y=4;y<t-4;y++)for(int x=5;x<w-5;x++){
    auto g=sample(x,y); if(g.a<128||g.g<138||g.g<g.b+55||g.g<g.r+22)continue;
    int m=min({w-1-x,x,(t-1-y)/2,155});
    for(int r=5;r<=m;r+=max(1,r/12)){
      auto b=sample(x+int(.89*r),y+int(.7*r)),p=sample(x-int(.8*r),y+int(1.16*r));
      if(b.a<128||p.a<128||b.b-b.r<42||b.g<124||p.r-p.g<28||p.b-p.g<31)continue;
      int score=0;
      for(float a=0;a<6.28;a+=.08f){
        auto v=sample(x+int(r*cos(a)),y+int(r*(1+sin(a))));
        if(v.a<120)continue;
        if(a<.34||a>5.47)score+=v.b-v.r>42&&v.g>110;
        if(a>.46&&a<1.6)score+=v.b-v.g>44&&v.r>128;
        if(a>2&&a<3.36)score+=v.r-v.g>22&&v.b-v.g>28;
        if(a>3.64&&a<4.96)score+=v.g-v.b>48&&v.g-v.r>21;
      }
      if(score>best){best=score;bx=x;by=y;br=r;}
    }
  }
  if(certain||best>24){
   cout<<best<<" "<<bx<<" "<<by<<" "<<br<<" "<<w<<" "<<t<<" "<<h<<" "<<key<<endl;
   ofstream dump(h+".tile",ios::binary);dump.write((char*)out.data(),out.size()*4);
  }
  found++;
 }
 cerr<<"checked "<<found<<endl;
}

