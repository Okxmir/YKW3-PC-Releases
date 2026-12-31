using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
class VisualProof {
 static void Main(){
 using(var sheet=new Bitmap(1060,883))
 using(var g=Graphics.FromImage(sheet))
 using(var r=new BinaryReader(File.OpenRead("Stage/final.bin"))){
 g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;g.Clear(Color.FromArgb(22,34,48));
 g.PixelOffsetMode=PixelOffsetMode.Half;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 using(var font=new Font("Segoe UI",24,FontStyle.Bold,GraphicsUnit.Pixel))g.DrawString("Yo-kai Pad    /    Icônes de la ROM agrandies 4×",font,Brushes.White,24,17);
 if(r.ReadInt32()!=25)throw new IOException();
 for(int i=0;i<25;i++){
 int left=r.ReadInt32(),top=r.ReadInt32(),w=r.ReadInt32(),h=r.ReadInt32();
 using(var b=new Bitmap(w,h)){
 for(int x=0;x<w;x++)for(int y=0;y<h;y++){
 int red=r.ReadByte(),green=r.ReadByte(),blue=r.ReadByte(),alpha=r.ReadByte();
 b.SetPixel(x,y,Color.FromArgb(alpha,red,green,blue));}
 if(i==8||i==2||i==24){
 var label=i==8?"Trophy":i==2?"Medal":"Friends";
 using(var approved=new Bitmap(@"..\..\HUDPreview\Focused\"+label+".png")){
 for(int x=0;x<w;x++)for(int y=0;y<h;y++)if(approved.GetPixel(x,y).ToArgb()!=b.GetPixel(x,y).ToArgb())throw new IOException(label);
 Console.WriteLine(label+" exact");}}
 int a=i%5*204+20,c=i/5*160+72;
 using(var bg=new LinearGradientBrush(new Rectangle(a,c,198,154),Color.FromArgb(87,146,153),Color.FromArgb(131,172,129),-34f))g.FillRectangle(bg,a,c,198,154);
 int size=i<23?151:94;
 g.DrawImage(b,a+(198-size)/2,c+(154-size)/2,size,size);
 }}
 sheet.Save("Stage/Icons.png",ImageFormat.Png);
 }}}
