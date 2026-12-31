using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
class Gallery{
 static string folder="Output/";
 static string[] ids={"fr","en","de","it","es"};
 static string[] countries={"Français","English","Deutsch","Italiano","Español"};
 static Color ink=Color.FromArgb(242,247,252),muted=Color.FromArgb(177,190,205),mint=Color.FromArgb(112,229,205),navy=Color.FromArgb(19,28,40),bg=Color.FromArgb(62,74,87);
 static void Label(Graphics g,string t,float x,float y,float size,Color c,bool bold=false){
  using(var font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
  using(var brush=new SolidBrush(c))g.DrawString(t,font,brush,x,y);
 }
 static void bar(Graphics g,int x,int y,int w,int h,Color c){using(var p=new SolidBrush(c))g.FillRectangle(p,x,y,w,h);}
 static void setup(Graphics g){g.Clear(navy);g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;g.PixelOffsetMode=PixelOffsetMode.Half;g.InterpolationMode=InterpolationMode.HighQualityBicubic;g.CompositingQuality=CompositingQuality.HighQuality;}
 static void image(Graphics g,string f,int x,int y,int w){
  using(var a=new Bitmap(folder+f+".png"))using(var att=new ImageAttributes()){
   att.SetWrapMode(WrapMode.TileFlipXY);g.DrawImage(a,new Rectangle(x,y,w,(int)Math.Round(w*(double)a.Height/a.Width)),0,0,a.Width,a.Height,GraphicsUnit.Pixel,att);
  }
 }
 static void Main(){
 using(var sheet=new Bitmap(884,912))using(var g=Graphics.FromImage(sheet))using(var scr=new Bitmap(@"C:/ExampleUser/AppData/Local/Temp/reference-image.png")){
 setup(g);Label(g,"Sur ta capture",22,13,22,ink,true);Label(g,"ANGLAIS     /     1080p",668,19,15,muted,true);
 var p=new Rectangle(24,58,600,224);g.DrawImage(scr,p,new Rectangle(100,641,600,224),GraphicsUnit.Pixel);
 g.DrawImage(scr,new Rectangle(628,58,232,224),new Rectangle(490,2,232,224),GraphicsUnit.Pixel);
 folder="Original/";
 Label(g,"A    ·    Fidèle aux pixels d’origine",22,306,22,mint,true);Label(g,"APERÇU HORS JEU",697,311,15,muted,true);
 bar(g,24,350,600,224,bg);bar(g,628,350,232,224,bg);
 image(g,"en-Radar",44,390,144);image(g,"en-Link",248,390,144);image(g,"en-Pad",456,389,148);image(g,"Watch",631,354,232);
 folder="Output/";
 Label(g,"B    ·    Contours lissés et lettres retravaillées",22,598,22,mint,true);Label(g,"APERÇU HORS JEU",697,604,15,muted,true);
 bar(g,24,642,600,224,bg);bar(g,628,642,232,224,bg);
 image(g,"en-Radar",44,682,144);image(g,"en-Link",248,682,144);image(g,"en-Pad",456,681,148);image(g,"Watch",631,646,232);
 Label(g,"Cadran assemblé à partir des pièces d’origine. La position de l’aiguille est indicative.",22,877,15,muted);
 sheet.Save("Comparison.png",ImageFormat.Png);}
 foreach(string choice in new[]{"Original","Output"}){
 folder=choice+"/";
 using(var sheet=new Bitmap(963,987))using(var g=Graphics.FromImage(sheet)){
 setup(g);Label(g,choice=="Original"?"A   /   Agrandissement fidèle":"B   /   Contours lissés",21,13,26,ink,true);
 Label(g,"5 LANGUES    /    APERÇU À 144 PX",676,23,15,mint,true);
 string[] headers={"Radar","Liaison","Recherche","Yo-kai Pad","Variante"};
 string[] names={"Radar","Link","Search","Pad","Green"};
 for(int i=0;i<5;i++)Label(g,headers[i],151+i*162,67,16,muted,true);
 for(int j=0;j<5;j++){
 int y=99+j*172;
 bar(g,144,y,795,166,bg);
 Label(g,countries[j],18,y+64,20,ink,true); Label(g,ids[j].ToUpper(),20,y+94,14,mint,true);
 for(int i=0;i<5;i++)image(g,ids[j]+"-"+names[i],153+i*162,y+11,144);}
 sheet.Save(choice=="Original"?"Languages-A.png":"Languages-B.png",ImageFormat.Png);}}
 using(var sheet=new Bitmap(982,1107))using(var g=Graphics.FromImage(sheet)){
 setup(g);Label(g,"Textures d’origine",21,14,24,ink,true);Label(g,"48 × 48  /  PIXELS GROSSIS 6 FOIS",690,24,15,muted,true);
 bar(g,24,64,934,307,bg);
 string[] names={"Radar","Link","Pad"};
 for(int i=0;i<3;i++){
 using(var a=new Bitmap(i==0?"en008.png":"en004.png")){
 g.InterpolationMode=InterpolationMode.NearestNeighbor;g.DrawImage(a,new Rectangle(33+314*i,73,288,288),new Rectangle(i==1?96:0,i==1?120:i==2?24:0,48,48),GraphicsUnit.Pixel);}}
 folder="Original/";
 Label(g,"A   /   Agrandissement fidèle",21,379,24,mint,true);bar(g,24,420,934,307,bg);
 g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 for(int i=0;i<3;i++)image(g,"en-"+names[i],33+i*314,429,288);
 folder="Output/";Label(g,"B   /   Contours lissés",21,738,24,mint,true);bar(g,24,780,934,307,bg);for(int i=0;i<3;i++)image(g,"en-"+names[i],33+i*314,789,288);
 sheet.Save("Zoom.png",ImageFormat.Png);}
 }}
