using System;
using System.IO;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Threading.Tasks;
class PadHD{
 const string root="Focused/";
 static string[] ids={"fr","en","de","es","it"};
 static string[] langs={"Français","English","Deutsch","Español","Italiano"};
 static Color ink=Color.FromArgb(245,248,254),muted=Color.FromArgb(184,200,215),mint=Color.FromArgb(106,234,201),navy=Color.FromArgb(19,31,44);
 static void Label(Graphics g,string t,float x,float y,float size,Color c,bool bold=false){
  using(var font=new Font("Segoe UI",size,bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel))
  using(var brush=new SolidBrush(c))g.DrawString(t,font,brush,x,y);
 }
 static void setup(Graphics g){g.Clear(navy);g.TextRenderingHint=TextRenderingHint.AntiAliasGridFit;g.PixelOffsetMode=PixelOffsetMode.Half;g.InterpolationMode=InterpolationMode.HighQualityBicubic;}
 static void over(Graphics g,string f,int x,int y,int w,int h,bool px=false){
  using(var a=new Bitmap(f+".png"))using(var att=new ImageAttributes()){
   att.SetWrapMode(WrapMode.TileFlipXY);g.InterpolationMode=px?InterpolationMode.NearestNeighbor:InterpolationMode.HighQualityBicubic;
   g.DrawImage(a,new Rectangle(x,y,w,h),0,0,a.Width,a.Height,GraphicsUnit.Pixel,att);
  }
 }
 static void export(){
 Directory.CreateDirectory(root);
 Filter.faithful=false;
 using(var src=new Bitmap("PadSource/en-local-002.png")){
 int[] X={0,112,480},Y={56,0,224},W={56,56,32};
 string[] files={"Trophy","Medal","Friends"};
 for(int i=0;i<3;i++){
 using(var raw=src.Clone(new Rectangle(X[i],Y[i],W[i],W[i]),PixelFormat.Format32bppArgb)){
 raw.Save(root+"Original-"+files[i]+".png",ImageFormat.Png);
 using(var hd=Filter.Scale(raw,0,0,W[i],W[i],4,0,.985))
 using(var crisp=Refine.Run(hd,2)){Focus.Apply(crisp);crisp.Save(root+files[i]+".png",ImageFormat.Png);}
 }
 }
 }}
 static void pair(Graphics g,int x,int y,string lg,string source){
 var state=g.Save();
 g.TranslateTransform(x,y);
 using(var color=new LinearGradientBrush(new Rectangle(0,0,488,238),Color.FromArgb(68,147,154),Color.FromArgb(143,188,121),-31f))g.FillRectangle(color,0,0,488,238);
 string layer="PadSource/"+lg+"-";
 bool px=source=="Original-";
 string icon=source=="Old-"?"PadHD/":root+source;
 over(g,layer+"Disc",67,36,173,173);
 over(g,layer+"Disc",287,36,173,173);
 over(g,icon+"Trophy",65,33,168,168,px);
 over(g,icon+"Medal",285,33,168,168,px);
 over(g,icon+"Friends",254,10,96,96,px);
 over(g,layer+"Trophies",52,130,192,96);
 over(g,layer+"Medals",272,130,192,96);
 g.Restore(state);
 }
 static void Main(){
 export();
 using(var b=new Bitmap(1024,348))using(var g=Graphics.FromImage(b)){
 setup(g);
 Label(g,"Agrandissement validé",16,11,22,ink,true);Label(g,"Netteté ajustée pour le 1080p",519,11,22,mint,true);
 pair(g,16,56,"en","Old-");pair(g,520,56,"en","");
 Label(g,"Aperçu hors jeu   /   taille comparable à la capture 1080p   /   libellés HD conservés",15,307,16,muted);
 b.Save(root+"Comparison.png",ImageFormat.Png);}
 using(var b=new Bitmap(1024,348))using(var g=Graphics.FromImage(b)){
 setup(g);
 Label(g,"ROM  ·  pixels agrandis",16,11,22,ink,true);Label(g,"ROM  ·  agrandissement filtré",519,11,22,mint,true);
 pair(g,16,56,"fr","Original-");pair(g,520,56,"fr","");
 Label(g,"Même dessin, mêmes couleurs de départ et même taille d’affichage. Les noms sont ceux du pack HD.",15,307,16,muted);
 b.Save(root+"Original-vs-HD.png",ImageFormat.Png);}
 using(var b=new Bitmap(1024,896))using(var g=Graphics.FromImage(b)){
 setup(g); for(int j=0;j<6;j++){
 int x=16+(j%2)*504,y=8+j/2*294;Label(g,j==0?"ROM  ·  pixels d’origine":langs[j-1]+"  ·  HD",x,y,20,j==0?muted:mint,true);
 pair(g,x,y+36,j==0?"fr":ids[j-1],j==0?"Original-":"");}
 b.Save(root+"Languages.png",ImageFormat.Png);}
 }}

