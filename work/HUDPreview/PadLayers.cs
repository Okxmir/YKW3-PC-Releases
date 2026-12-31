using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Drawing;
using System.Drawing.Imaging;
class PadLayers {
 [DllImport(@"..\SingleROM\Kit\zstd.dll",CallingConvention=CallingConvention.Cdecl)]static extern ulong ZSTD_decompress(byte[] dest,ulong max,byte[] input,ulong n);
 static void Main(){
 foreach(string lg in new[]{"fr","en","it","es","de"}){
 string path=@"..\..\YoKaiWatch3\HD\Langues\"+lg+@"\Enseignes.yhp";
 if(!File.Exists(path))path=@"..\SingleROM\Proof\Languages\"+lg+@"\Graphics.yhp";
 string[] keys=new string[3];
 var d=@"..\SingleROM\Proof\"+lg+@"\Index\";
 if(lg=="fr")d=@"D:\YoKaiWatch3-1080p\Verifications\SingleROM\fr\Index\";
 var table=File.ReadAllLines(d+"textures.tsv");var lookup=File.ReadAllLines(d+"keys.txt");
 for(int j=1;j<table.Length;j++)if(table[j].Contains("mm_top_d00_"+lg+".xa/00"))keys[int.Parse(Path.GetFileNameWithoutExtension(table[j].Split('\t')[11]))]=lookup[j-1];
 Console.WriteLine(lg+" "+String.Join(" ",keys));
 using(var f=new BinaryReader(File.OpenRead(path))){
 if(Encoding.ASCII.GetString(f.ReadBytes(8))!="YWHDSG01")throw new IOException();
 int n=f.ReadInt32();if(f.ReadInt32()!=32)throw new IOException();
 byte[] buffer=new byte[64*1024*1024];var compressed=f.ReadBytes((int)f.BaseStream.Length);
 ulong m=ZSTD_decompress(buffer,(ulong)buffer.Length,compressed,(ulong)compressed.Length);
 if(m>(ulong)buffer.Length)throw new IOException();
 using(var stream=new BinaryReader(new MemoryStream(buffer))){
 for(int i=0;i<n;i++){
 var id=stream.ReadUInt64().ToString("x16");
 stream.ReadBytes(8);
 int x=stream.ReadUInt16(),y=stream.ReadUInt16(),w=stream.ReadUInt16(),h=stream.ReadUInt16();
 stream.ReadBytes(8);
 var data=stream.ReadBytes(w*h*4);
 int k=Array.IndexOf(keys,id);if(k<0)continue;
 string name="";
 if(k==0&&x==272&&y==160)name="Disc";
 if(k==1&&x==192*4&&y==128*4)name="Trophies";
 if(k==1&&x==448*4&&y==96*4)name="Medals";
 if(k==2&&x==0&&y==56*4)name="Old-Trophy";
 if(k==2&&x==112*4&&y==0)name="Old-Medal";
 if(k==2&&x==480*4&&y==224*4)name="Old-Friends";
 if(name=="")continue;
 using(var b=new Bitmap(w,h)){
 for(int a=0;a<w;a++)for(int z=0;z<h;z++){
 int j=4*(a*h+z);b.SetPixel(a,z,Color.FromArgb(data[j+3],data[j],data[j+1],data[j+2]));}
 b.Save("PadSource/"+lg+"-"+name+".png",ImageFormat.Png);}
 }
 if((ulong)stream.BaseStream.Position!=m)throw new IOException();
 }
 }
 }
 }
}
