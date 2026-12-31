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
 ifstream source("../native-fr-256.rgba",ios::binary);
 vector<P> ref(256*256);source.read((char*)ref.data(),ref.size()*4);
 int ox[3]={192,48,144},oy[3]={24,120,120};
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
  for(int i=0;i<3;i++){
    int best=99999,bx=0,by=0,br=0;
    for(int r=4;r<=min({w/8,t/5,46});r+=max(1,r/6)){
      vector<int> offsets;vector<P> colors;
      for(int u:{13,25,32,19,10,37,29,16,22,34,27,19,16,27,12,35,20,25,28,21,30,22,26,33,17}){
       int v=4+(7*colors.size())%18;
       offsets.push_back((v-4)*r/3*w+(u-10)*r/3);colors.push_back(ref[(oy[i]+v)*256+ox[i]+u]);
      }
      for(int y=0;y<t-17*r/3;y+=max(1,r/3))for(int x=0;x<w-27*r/3;x+=max(1,r/3)){
        int sum=0;
        for(int k=0;k<colors.size();k++){
         P a=colors[k],b=out[y*w+x+offsets[k]];
         sum+=abs(a.r-b.r)+abs(a.g-b.g)+abs(a.b-b.b)+255-b.a;
         if(sum>min(best,2900)||sum>1200+120*k)break;
         if(k==colors.size()-1){best=sum;bx=x;by=y;br=r;}
        }
      }
    }
    if(best<2900){
       cout<<i<<" "<<best<<" "<<bx<<" "<<by<<" "<<br<<" "<<w<<" "<<t<<" "<<h<<" "<<key<<endl;
       if(best<2175){ofstream dump(h+".tile",ios::binary);dump.write((char*)out.data(),out.size()*4);}
    }
  }
  found++;
 }
 cerr<<"checked "<<found<<endl;
}
