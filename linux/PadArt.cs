using System;
using System.IO;
using System.Drawing;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
internal static class PadArt {
 const string SourceSHA="A8F94E540521A0FE566E5B225142560905137F979068EDCEBCCCB5FF11CF6F69";
 [DllImport(@"Builder/libykw3codec.so",CallingConvention=CallingConvention.Cdecl)]
 static extern int rgba8(byte[] input,int length,int w,int h,int fmt,byte[] buf);
 public static bool CheckCodec(){
    return rgba8(new byte[128],128,8,8,4,new byte[256])!=0;
 }
 // Only a supported local cartridge atlas is accepted. No bitmap resources are embedded.
 public static void Build(string path,long offset,string destination){
    byte[] data;
    using(var file=new BinaryReader(File.OpenRead(path))){
       file.BaseStream.Position=offset;
       data=file.ReadBytes(512*256*2);
    }
    using(var sha=SHA256.Create()){
       if(BitConverter.ToString(sha.ComputeHash(data)).Replace("-","")!=SourceSHA)
          throw new InvalidDataException("Cartridge menu atlas mismatch.");
    }
    var rgba=new byte[512*256*4];
    if(rgba8(data,data.Length,512,256,4,rgba)==0)throw new IOException("Unable to decode menu icons.");
    var records=new byte[25][];
    Parallel.For(0,25,new ParallelOptions{MaxDegreeOfParallelism=Math.Min(4,Environment.ProcessorCount)},i=>{
       int size=i<23?56:32, x0=i<23?56*(i%8):448+(i-23)*32,y0=i<23?56*(i/8):224;
       using(var art=new Bitmap(size,size)){
          for(int y=0;y<size;y++)for(int x=0;x<size;x++){
             int u=x0+x,v=y0+y;
             int p=4*((v/8*8+u%8)*512+u/8*8+v%8);
             art.SetPixel(x,y,Color.FromArgb(rgba[p+3],rgba[p],rgba[p+1],rgba[p+2]));
          }
          // Restrict both filtering passes to the source cell, including its alpha.
          using(var scaled=Filter.Scale(art,0,0,size,size,4,.985))
          using(var result=Refine.Run(scaled,2))
          using(var record=new MemoryStream())
          using(var writer=new BinaryWriter(record)){
             Focus.Apply(result);
             writer.Write(4*x0);writer.Write(4*y0);writer.Write(result.Width);writer.Write(result.Height);
             for(int x=0;x<result.Width;x++)for(int y=0;y<result.Height;y++){
                var c=result.GetPixel(x,y);
                writer.Write(c.R);writer.Write(c.G);writer.Write(c.B);writer.Write(c.A);
             }
             records[i]=record.ToArray();
          }
       }
    });
    using(var f=new BinaryWriter(new FileStream(destination,FileMode.CreateNew,FileAccess.Write,FileShare.None))){
       f.Write(25);foreach(var r in records)f.Write(r);
    }
 }
}
