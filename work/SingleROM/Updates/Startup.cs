using System;
using System.IO;
using System.Net;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

internal static class Startup {
    static void Log(string message){
        try{File.AppendAllText(Path.Combine(Kit.store,"Updates.log"),DateTime.UtcNow.ToString("s")+"Z "+message+Environment.NewLine);}catch{}
    }
    static Brush Color(string value){return (Brush)new BrushConverter().ConvertFromString(value);}
    static Window Notice(Version version, TextBlock line, ProgressBar bar){
        var box=new StackPanel();
        box.Children.Add(new TextBlock{Text="YO-KAI WATCH 3    /    PC",Background=Color("#16264E"),
            Foreground=Color("#FFDA50"),FontWeight=FontWeights.Bold,Padding=new Thickness(25,14,25,14)});
        box.Children.Add(new TextBlock{Text="Updating to "+version,FontSize=23,FontWeight=FontWeights.Bold,Margin=new Thickness(25,17,25,8)});
        box.Children.Add(line);box.Children.Add(bar);
        box.Children.Add(new TextBlock{Text="Your saves and HD packs stay in place.",Foreground=Color("#486281"),FontSize=13,Margin=new Thickness(25,0,25,22)});
        return new Window{Title="PC Launcher",Width=420,SizeToContent=SizeToContent.Height,WindowStartupLocation=WindowStartupLocation.CenterScreen,
            WindowStyle=WindowStyle.None,ResizeMode=ResizeMode.NoResize,Content=box,Foreground=Color("#183059"),FontSize=15};
    }
    internal static bool Check(string[] args,out string suffix){
        suffix="";
        TextBlock line=new TextBlock{Text="Checking files",Margin=new Thickness(25,0,25,0)};
        ProgressBar bar=new ProgressBar{Margin=new Thickness(25,14,25,12),Height=8,Foreground=Color("#1477CF")};
        var updater=new Updater(Kit.root,Updater.Download,(label,n)=>line.Dispatcher.Invoke(new Action(()=>{line.Text=label;bar.Value=n;})));
        try{
            updater.Recover();
            suffix="   ·   v"+updater.Current;
            if(args.Length>0 || File.Exists(Path.Combine(Kit.store,"Offline.txt")))return false;
            ServicePointManager.SecurityProtocol|=SecurityProtocolType.Tls12;
            var check=Task.Run(()=>updater.Newer(Updater.Download("latest/download/Update.txt",65536)));
            if(!check.Wait(2800)){Log("Check timed out. Continuing with "+updater.Current);return false;}
            var next=check.Result;
            if(next==null)return false;
            var notice=Notice(next.Version,line,bar);
            Exception failure=null;bool done=false;
            notice.Closing+=(s,e)=>{if(!done)e.Cancel=true;};
            notice.ContentRendered+=async delegate {
                try{await Task.Run(()=>updater.Install(next));}
                catch(Exception e){failure=e;}
                finally{done=true;notice.Close();}
            };
            notice.ShowDialog();
            if(failure!=null)throw failure;
            if(!done)return false;
            Log("Installed "+next.Version);
            return true;
        }catch(Exception e){
            var reason=e.GetBaseException();
            Log("Using installed version. "+reason.Message);
            if(File.Exists(Path.Combine(Kit.root,".Updates","Pending.txt")))
                throw new IOException("An update needs recovery. Close all game windows and reopen Launcher.exe. See Data\\Updates.log.");
            if(!(reason is WebException))suffix+="   ·   Update deferred";
            return false;
        }
    }
}
