using System;
using System.IO;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Drawing.Imaging;
using System.Text.RegularExpressions;
class Sources {
 [DllImport(@"..\..\SingleROM\Kit\Builder\codec.dll",CallingConvention=CallingConvention.Cdecl)]
 static extern int rgba8(byte[] input,int length,int w,int h,int fmt,byte[] buf);
 static void Main(string[] args){
 var dir=args[0];
 Directory.CreateDirectory("atlas");
 using(var file=File.OpenRead(dir+"/tiles.bin")){
 foreach(var line in File.ReadLines(dir+"/Index/textures.tsv")){
 var d=line.Split('\t');var name=d[11];
 if(d[9]!="0"||!Regex.IsMatch(name,args[1]))continue;
 int w=int.Parse(d[1]),h=int.Parse(d[2]); if(w<64||h<64)continue;var t=new byte[int.Parse(d[7])];var p=new byte[w*h*4];
 file.Position=long.Parse(d[6]);if(file.Read(t,0,t.Length)!=t.Length || rgba8(t,t.Length,w,h,int.Parse(d[3]),p)==0)throw new IOException();
 using(var b=new Bitmap(w,h)){
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 int i=4*((y/8*8+x%8)*w+(x/8*8+y%8));
 b.SetPixel(x,y,Color.FromArgb(p[i+3],p[i],p[i+1],p[i+2]));}
 b.Save("atlas/"+name.Substring(10).Replace("/","-")+".png",ImageFormat.Png);
 }}}}
}
