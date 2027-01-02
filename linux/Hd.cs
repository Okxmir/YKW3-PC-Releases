using System.Diagnostics;
using System.Drawing;

// The Pad filters use only straight ARGB pixels. Keep their exact math without GDI+.
public sealed class Bitmap : IDisposable {
    readonly Color[] pixels;
    public int Width {get;}
    public int Height {get;}
    public Bitmap(int w,int h){Width=w;Height=h;pixels=new Color[checked(w*h)];}
    public void SetPixel(int x,int y,Color color)=>pixels[y*Width+x]=color;
    public Color GetPixel(int x,int y)=>pixels[y*Width+x];
    public void Dispose(){}
}
static class Hd {
    public static void Build(string rom,int n,bool movies,Action<int,string> report){
        if(Kit.AssetPath!=Kit.assets)throw new IOException("Unset YKW3_PACKS before building to local storage.");
        var start=Kit.Command(Kit.home,"python3","-I","-B","-u",Path.Combine(Kit.root,"Builder","linux_setup.py"));
        if(!movies)start.ArgumentList.Add("--textures");
        var env=start.Environment;
        env["Y3_LANGUAGE"]=Kit.ids[n];env["Y3_WORK"]=Kit.Data("Work/"+Kit.ids[n]);
        env["Y3_PACK"]=Kit.assets;env["Y3_HOME"]=Kit.home;
        env["Y3_ROM"]=Path.GetFullPath(rom);env["Y3_CODE"]=Kit.Module(n);
        env.Remove("Y3_PENDING_CODE");
        start.RedirectStandardOutput=start.RedirectStandardError=true;
        var gate=new object();
        void Line(object sender,DataReceivedEventArgs e){
            if(e.Data is not string line)return;
            lock(gate){
                File.AppendAllText(Kit.Data("Build.log"),line+"\n");
                var parts=line.Split(' ',2);
                if(parts.Length==2&&parts[0].StartsWith('@')&&int.TryParse(parts[0][1..],out int pct))report(pct,parts[1]);
            }
        }
        using var p=new Process{StartInfo=start};
        p.OutputDataReceived+=Line;p.ErrorDataReceived+=Line;
        report(0,"Preparing Linux HD tools");
        p.Start();p.BeginOutputReadLine();p.BeginErrorReadLine();p.WaitForExit();
        if(p.ExitCode!=0)throw new IOException("HD build failed. Check Data/Build.log and the Python requirements.");
    }
}
