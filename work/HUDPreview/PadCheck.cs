using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
class PadCheck{
 static void Main(){
 using(var sheet=new Bitmap(4*224,4*224))using(var g=Graphics.FromImage(sheet))using(var src=new Bitmap("PadSource/en-local-002.png")){
 g.Clear(Color.FromArgb(110,157,153));
 g.InterpolationMode=InterpolationMode.NearestNeighbor;g.PixelOffsetMode=PixelOffsetMode.Half;
 int[] X={0,112,480,448},Y={56,0,224,224},W={56,56,32,32};
 for(int i=0;i<4;i++){
 g.DrawImage(src,new Rectangle(i*224,0,4*W[i],4*W[i]),new Rectangle(X[i],Y[i],W[i],W[i]),GraphicsUnit.Pixel);
 for(int j=1;j<=3;j++){Filter.faithful=j==1;
 using(var b=Filter.Scale(src,X[i],Y[i],W[i],W[i],4,0,j==2?.82:1.25))g.DrawImageUnscaled(b,i*224,j*224);}
 }
 sheet.Save("PadCheck.png",ImageFormat.Png);
 }}}
