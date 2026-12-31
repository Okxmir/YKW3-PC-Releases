using System;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
namespace YW3PC {
public sealed partial class Fenetre {
    internal void Capture(string name,int tab=-1){
        if(tab>=0)Montrer(tab);
        var size=new Size(1040,620);
        racine.Measure(size);racine.Arrange(new Rect(size));racine.UpdateLayout();
        var img=new RenderTargetBitmap(1040,620,96,96,PixelFormats.Pbgra32);
        img.Render(racine);
        var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(img));
        using(var file=File.Create(name+".png"))png.Save(file);
    }
    internal void TestEstimate(string output){
        Choose(0);ResetTime();clock.Stop();
        if(!remaining.Text.Contains("Calculating"))throw new Exception("Premature estimate");
        Update(-3,"120");
        if(!remaining.Text.Contains("Download remaining"))throw new Exception("Wrong scope");
        Update(-3,"0");Update(-1,"3605");Update(-2,"2400");
        if(!remaining.Text.EndsWith("01:00:05"))throw new Exception("Parallel workers: "+remaining.Text);
        Update(-1,"0");
        if(!remaining.Text.EndsWith("00:40:00"))throw new Exception("Native completed");
        Update(-2,"922");
        run.Content="Building…";run.IsEnabled=browse.IsEnabled=false;
        Capture(output+"/timing");
        Update(-2,"0");
        if(!remaining.Text.Contains("Finishing"))throw new Exception("Finishing");
        Choose(2);ResetTime();clock.Stop();Update(-1,"90035");
        if(!remaining.Text.EndsWith("25:00:35"))throw new Exception("Long build");
        ResetTime();clock.Stop();if(!remaining.Text.Contains("Calculating"))throw new Exception("Reset");
    }
    internal void TestSettings(){
        profil.Set("discord_presence",false);
        profil.Set("frame_interpolation",false); Enregistrer(false);
        if(Kit.Settings()["discord_presence"]!="0")throw new Exception("Discord opt-out failed");
        if(Kit.Settings()["frame_interpolation"]!="0")throw new Exception("Save failed");
        Reinitialiser(); Enregistrer(false);
        if(Kit.Settings()["frame_interpolation"]!="1")throw new Exception("Default failed");
        if(Kit.Settings()["discord_presence"]!="0")throw new Exception("Reset changed privacy settings");
    }
}
class Preview{
 [STAThread] static int Main(string[] args){
  try{
    var app=new Application();
    var prof=new Profil();
    foreach(string file in Directory.GetFiles(args[1],"*.3ds"))File.AppendAllText(args[0]+"/detect.log",Kit.labels[Kit.Detect(file)]+" "+Path.GetFileName(file)+"\n");
    var form=new Fenetre(prof,true);
    form.Capture(args[0]+"/builder");
    form.Update(19,"Compiling x64  ·  55 / 125");form.Update(39,"Building HD textures  ·  Interface");
    form.Capture(args[0]+"/progress");form.TestEstimate(args[0]);
    if(prof.Selection>=0){
        var config=new Fenetre(prof);
        for(int i=0;i<5;i++)config.Capture(args[0]+"/launcher"+i,i);
        config.TestSettings();
    }
    return 0;
  }catch(Exception e){File.WriteAllText(args[0]+"/preview.log",e.ToString());return 1;}
 }
}
}
