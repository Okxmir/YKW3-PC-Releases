using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Threading.Tasks;
class Export{
 const int S=6;
 static Bitmap gear;
 static Bitmap Part(int x,int y,int w,int h){return Filter.Scale(gear,x,y,w,h,S,0,.92);}
 static void Watch(){
  using(gear=new Bitmap("en002.png"))
  using(var watch=new Bitmap(64*S,58*S))using(var g=Graphics.FromImage(watch)){
    g.InterpolationMode=InterpolationMode.HighQualityBicubic;g.PixelOffsetMode=PixelOffsetMode.Half;
    g.DrawImageUnscaled(Part(1,83,21,21),0,0);
    g.DrawImageUnscaled(Part(32,72,12,12),3*S,2*S);g.TranslateTransform(5*S,0);
    g.DrawImage(Part(64,34,34,34),7*S,11*S,36*S,36*S);
    var ring=Part(0,22,50,50);
    for(int y=0;y<ring.Height;y++)for(int x=0;x<ring.Width;x++){double dx=x+.5-25*S,dy=y+.5-25*S; if(dx*dx+dy*dy>24*24*S*S)ring.SetPixel(x,y,Color.Transparent);}
    g.DrawImageUnscaled(ring,0,4*S);
    g.DrawImageUnscaled(Part(51,45,12,12),19*S,32*S);
    var mark=g.Save();g.TranslateTransform(25*S,29*S);g.RotateTransform(116);g.DrawImageUnscaled(Part(54,25,4,5),-2*S,-22*S);g.Restore(mark);
    var save=g.Save();g.TranslateTransform(25*S,29*S);g.RotateTransform(26);
    g.DrawImageUnscaled(Part(49,0,8,24),-4*S,-20*S);g.Restore(save);
    var sun=Part(34,98,15,15);
    for(int y=0;y<sun.Height;y++)for(int x=0;x<sun.Width;x++){double dx=x+.5-7.5*S,dy=y+.5-7.5*S; if(dx*dx+dy*dy>6.85*6.85*S*S)sun.SetPixel(x,y,Color.Transparent);}
    g.DrawImageUnscaled(sun,41*S,42*S);
    watch.Save(Filter.faithful?"Original/Watch.png":"Output/Watch.png",ImageFormat.Png);
  }
 }
 static void Main(string[] args){
 Filter.faithful=args.Length>0; string dest=Filter.faithful?"Original/":"Output/";Directory.CreateDirectory(dest);
 Directory.CreateDirectory("Output");
 Watch();
 foreach(var lg in new[]{"en","fr","de","it","es"}){
 Filter.lang=lg;
 Parallel.For(0,6,new ParallelOptions{MaxDegreeOfParallelism=4},i=>{
 string name=new[]{"Radar","Link","Pad","Search","Green","PadAlt"}[i];
 using(var b=Filter.icon(lg,i,S,.92))b.Save(dest+lg+"-"+name+".png",ImageFormat.Png);
 });
 }}
}
