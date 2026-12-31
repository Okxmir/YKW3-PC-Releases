using System;
using System.Drawing;
using System.Drawing.Imaging;
class AlphaCheck{
 static void Main(){
 using(var sheet=new Bitmap(600,452))using(var g=Graphics.FromImage(sheet)){
 g.Clear(Color.FromArgb(251,251,251));g.FillRectangle(Brushes.Black,0,226,600,226);
 int x=4;
 foreach(var file in new[]{"Trophy","Medal","Friends"}){
 using(var b=new Bitmap("PadHD/"+file+".png")){
 g.DrawImageUnscaled(b,x,1);g.DrawImageUnscaled(b,x,227);x+=b.Width+6;
 int margin=0;for(int u=0;u<b.Width;u++)for(int v=0;v<b.Height;v++)if((u==0||v==0||v==b.Height-1||u==b.Width-1)&&b.GetPixel(u,v).A!=0)margin++;
 Console.WriteLine(file+" "+b.Size+" edge="+margin);}}
 sheet.Save("PadHD/Alpha.png",ImageFormat.Png);
 }}}
