using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Text;
using System.Net;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using YW3PC;
using System.Collections.Generic;

internal static class Kit {
 internal static string root=AppDomain.CurrentDomain.BaseDirectory;
 internal static string store=Path.Combine(root,"Data");
 internal static string[] ids={"en","fr","de","it","es"};
 internal static string[] labels={"English","French","German","Italian","Spanish"};
 internal static string[] sums={"a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994","8259aa5bec696ac8815dcc7f9b62bd18c63ba13e6b2826a268fe63ff0ab23b58","4f2e0611274913984577affdae5496b42c51c7ac53190d73a76680e77e2e041e","5bfb59adb94d8b7fe9e7243c14f1d5314322338741c571f994c7cac351116ea4","a8619b2e04464619aa0eac6873d5edaa826aad573434f1a499d902aea9341ad8"};
 internal static string zigName="zig-windows-x86_64-0.13.0";
 internal static string zigHash="d859994725ef9402381e557c60bb57497215682e355204d754ee3df75ee3c158";
 static readonly object gate=new object();
 internal static Action<int,string> progress;
 internal static void Status(int n,string s){
    lock(gate){
      File.AppendAllText(Path.Combine(store,"Build.log"),DateTime.Now.ToString("T")+" "+(n<0?"ETA "+(n==-1?"native":n==-2?"render":"download")+" (s) ":"")+s+Environment.NewLine);
      if(progress!=null)progress(n,s);
    }
 }
 internal static string Hash(string path){
    using(var sha=new SHA256Cng())using(var file=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,1048576,FileOptions.SequentialScan))return BitConverter.ToString(sha.ComputeHash(file)).Replace("-","").ToLowerInvariant();
 }
 internal static string Arg(string val){return "\""+val+"\"";}
 internal static void Exec(string cmd,string args,string cwd){
    var p=new ProcessStartInfo(cmd,args){WorkingDirectory=cwd,UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true};
    p.EnvironmentVariables["ZIG_GLOBAL_CACHE_DIR"]=Path.Combine(store,"Compiler","cache");
    p.EnvironmentVariables["ZIG_LOCAL_CACHE_DIR"]=Path.Combine(cwd,"cache");
    using(var proc=Process.Start(p)){
      var stdout=proc.StandardOutput.ReadToEndAsync();
      var stderr=proc.StandardError.ReadToEndAsync();
      proc.WaitForExit();
      Task.WaitAll(stdout,stderr);
      if(proc.ExitCode!=0){
        string s=Path.GetFileName(cmd)+"  "+proc.ExitCode+"\n"+stderr.Result+"\n"+stdout.Result;
        Status(0,s.Substring(0,Math.Min(1800,s.Length)));
        throw new Exception("Failed to run "+Path.GetFileName(cmd)+". See Data\\Build.log.");
      }
    }
 }
 internal static string Compiler(){
    string dir=Path.Combine(store,"Compiler"); Directory.CreateDirectory(dir);
    string archive=Path.Combine(dir,"zig.zip"), exe=Path.Combine(dir,zigName,"zig.exe");
    if(File.Exists(exe)&&File.Exists(exe+".sha256")&&File.ReadAllText(exe+".sha256")==Hash(exe))return exe;
    if(!File.Exists(archive)||Hash(archive)!=zigHash){
      Status(5,"Downloading Zig 0.13.0  /  76 MB");
      ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
      using(var client=new WebClient()){
         client.DownloadFile("https://ziglang.org/download/0.13.0/"+zigName+".zip",archive);
      }
    }
    if(Hash(archive)!=zigHash)throw new IOException("Zig verification failed. Please retry.");
    Status(9,"Installing the local compiler");
    Exec(Path.Combine(Environment.SystemDirectory,"tar.exe"),"-xf zig.zip",dir);
    File.WriteAllText(exe+".sha256",Hash(exe)); return exe;
 }
 internal static string Module(int lg){return Path.Combine(store,"modules","yw3_eur_"+ids[lg]+".dll");}
 internal static readonly string[] codes={"ALZP","ALZF","ALZD","ALZI","ALZS"};
 internal static int Detect(string file){
    using(var reader=new BinaryReader(File.OpenRead(file))){
       var f=reader.BaseStream;
       if(f.Length!=4294967296L)throw new IOException("Choose a full 4 GiB European .3ds cartridge.");
       f.Position=0x100;
       if(reader.ReadUInt32()==0x4453434e){
         f.Position=0x120; long pos=512L*reader.ReadUInt32();
         if(pos>=512 && pos+512<=f.Length){
           f.Position=pos+0x100;
           if(reader.ReadUInt32()==0x4843434e){
             f.Position=pos+0x118; ulong id=reader.ReadUInt64();
             f.Position=pos+0x150; string product=Encoding.ASCII.GetString(reader.ReadBytes(10));
             for(int i=0;i<ids.Length;i++)
                if(id==0x00040000001d6800UL+256UL*(ulong)i && product=="CTR-P-"+codes[i])return i;
           }
         }
       }
    }
    throw new IOException("Unrecognized cartridge. See Readme.txt for supported editions.");
 }
 internal static Dictionary<string,string> Settings(){
    string ini=Path.Combine(store,"settings.ini");
    var cfg=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
    foreach(string row in new[]{"fullscreen=1","frame_interpolation=1","vsync=1","gpu_renderer=1","resolution=5","single_screen=1","widescreen=1","hd_focus=1","fusion=1","smooth_edges=1","hud_size=100","camera_zoom=100","check_updates=0","online=0","ai_upscale=0","show_launcher=0","volume=100"}.Concat(File.Exists(ini)?File.ReadAllLines(ini):new string[0])){
       int i=row.IndexOf('=');
       if(i>0)cfg[row.Substring(0,i)]=row.Substring(i+1);
    }
    // Engine rewrites settings.ini with its own keys on exit.
    cfg["discord_presence"]=DiscordPresence.Enabled(store)?"1":"0";
    return cfg;
 }
 static void Commit(string name,IEnumerable<string> rows){
    string path=Path.Combine(store,name),temp=path+".writing";
    File.WriteAllLines(temp,rows,new UTF8Encoding(false));
    if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
 }
 internal static void Save(Dictionary<string,string> cfg){
    string presence;
    if(cfg.TryGetValue("discord_presence",out presence))
        Commit("DiscordPresence.txt",new[]{presence=="1"?"1":"0"});
    Commit("settings.ini",cfg.Where(x=>x.Key!="discord_presence").Select(x=>x.Key+"="+x.Value));
 }
 static void Compile(string file,int n){
    string module=Module(n);
    if(!(File.Exists(module)&&File.Exists(module+".sha256")&&File.ReadAllText(module+".sha256")==Hash(module))){
      Directory.CreateDirectory(Path.GetDirectoryName(module));
      string zig=Compiler();
      // Reuse objects after an interruption only when every build input matches.
      string sdk=Path.Combine(root,"sdk");
      string signature=sums[n]+zigHash+"-O1-v1-"+String.Join("",Directory.GetFiles(sdk).OrderBy(x=>x).Concat(new[]{Path.Combine(root,"tools","recomp.exe"),Path.Combine(root,"tools","ctrx.exe")}).Select(x=>Path.GetFileName(x)+Hash(x)));
      string key;
      using(var sha=new SHA256Cng())key=BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(signature))).Replace("-","").Substring(0,20);
      string tmp=Path.Combine(store,"Work","x64-"+ids[n]+"-"+key);
      Directory.CreateDirectory(tmp);
      string manifest=Path.Combine(tmp,"sources.ready");
      string generated=Path.Combine(tmp,"c");
      Func<string> index=()=>String.Join("",Directory.GetFiles(generated).OrderBy(a=>a).Select(a=>Path.GetFileName(a)+Hash(a)));
      bool reuse=File.Exists(manifest)&&Directory.Exists(generated)&&File.ReadAllText(manifest)==index();
      if(!reuse){
      Status(11,labels[n]+"  ·  Reading game code");
      Exec(Path.Combine(root,"tools","ctrx.exe"),"--code-only "+Arg(file)+" source",tmp);
      Status(13,"Translating ARM functions");
      Exec(Path.Combine(root,"tools","recomp.exe"),"emit source c",tmp);
      }
      var src=Directory.GetFiles(Path.Combine(tmp,"c"),"*.c").Concat(Directory.GetFiles(sdk,"*.c")).OrderByDescending(x=>new FileInfo(x).Length).ToArray();
      if(src.Length!=125||File.ReadLines(Path.Combine(tmp,"c","funcs.h")).Count(l=>l.StartsWith("void f_"))!=38741)throw new Exception("Code generation incomplete.");
      if(!reuse)File.WriteAllText(manifest,index());
      string[] obj=src.Select(a=>Path.GetFileNameWithoutExtension(a)+".o").ToArray();
      int done=0;
      var bytes=src.Select(a=>new FileInfo(a).Length).ToArray();
      long remaining=bytes.Sum(),translated=0;
      var watch=Stopwatch.StartNew();
      Status(15,"Compiling x64  ·  "+src.Length+" files");
      Parallel.For(0,src.Length,new ParallelOptions{MaxDegreeOfParallelism=Workers()},i=>{
        string item=Path.Combine(tmp,obj[i]),stamp=item+".sha256";
        bool fresh=!File.Exists(item)||!File.Exists(stamp)||Hash(item)!=File.ReadAllText(stamp);
        if(fresh){
          Exec(zig,"cc -c -O1 -g0 -ffp-contract=off -fwrapv -w -I"+Arg(sdk)+" -Ic "+Arg(src[i])+" -o "+obj[i],tmp);
          File.WriteAllText(stamp,Hash(item));
        }
        lock(gate){
          remaining-=bytes[i];
          if(fresh)translated+=bytes[i];
          if(translated>0 && watch.Elapsed.TotalSeconds>=2 && remaining>0)
             Status(-1,Math.Ceiling(watch.Elapsed.TotalSeconds*remaining/translated).ToString(System.Globalization.CultureInfo.InvariantCulture));
          ++done; Status(15+done*10/src.Length,"Compiling x64  ·  "+done+" / "+src.Length);
        }
      });
      Status(-1,"0");
      Status(26,"Linking the game module for "+ids[n].ToUpperInvariant());
      File.WriteAllLines(Path.Combine(tmp,"objects.rsp"),obj,Encoding.ASCII);
      Exec(zig,"cc -shared -O1 -s -o game.dll @objects.rsp",tmp);
      string built=Path.Combine(tmp,"game.dll");
      if(new FileInfo(built).Length<1000000)throw new IOException("Incomplete game module.");
      if(File.Exists(module))File.Move(module,module+"."+DateTime.Now.Ticks+".previous");
      File.Move(built,module);
      File.WriteAllText(module+".sha256",Hash(module));
    }
    Status(-1,"0");
    Status(26,"Native module ready");
 }
 [System.Runtime.InteropServices.DllImport("kernel32.dll")]
 static extern bool GetPhysicallyInstalledSystemMemory(out ulong kb);
 static int Workers(){
    ulong kb;
    int limit=GetPhysicallyInstalledSystemMemory(out kb)?(int)(kb/2097152):4;
    return Math.Max(1,Math.Min(10,Math.Min(limit,Environment.ProcessorCount/2)));
 }
 internal sealed class GameStopped : IOException {
    internal GameStopped():base("The game was closed (0xCFFFFFFF). This can happen when the window stops responding."){}
 }
 internal static void CheckGameExit(int exitCode){
    if(exitCode==unchecked((int)0xCFFFFFFF))throw new GameStopped();
    if(exitCode!=0)throw new IOException("Game closed with code "+exitCode+". See Data\\Logs.");
 }
 internal static void StartOptions(ProcessStartInfo start,bool recovery){
    start.EnvironmentVariables.Remove("YKW3_SAFE_START");
    if(!recovery)return;
    start.EnvironmentVariables["YKW3_SAFE_START"]="1";
    start.EnvironmentVariables["YKW3_SERIAL_TEXTURES"]="1";
 }
 internal static int Prepare(string input,int language,int mode,bool launch,bool recovery=false){

    string file=Path.GetFullPath(input);
    Status(1,"Checking cartridge");
    int n=Detect(file);
    if(language>=0 && language!=n)throw new IOException("Cartridge language changed.");
    var fi=new FileInfo(file);
    string id=file+"|"+fi.Length+"|"+fi.LastWriteTimeUtc.Ticks;
    string record=Path.Combine(store,"Cartridge.txt");
    string[] info=File.Exists(record)?File.ReadAllLines(record):new string[0];
    if(!(info.Length==2&&info[0]==id&&info[1]==sums[n])){
       Status(2,"Verifying "+labels[n]+" cartridge  /  SHA-256");
       if(Hash(file)!=sums[n])throw new IOException("Cartridge checksum mismatch. Use an unmodified supported dump.");
       Commit("Cartridge.txt",new[]{id,sums[n]});
    }
    if(mode==2)Compile(file,n);
    else{
       // Independent workers read the same cartridge. Only native decoder calibration needs the DLL.
       string marker=Path.Combine(store,Guid.NewGuid().ToString("N")+".pending");
       File.WriteAllText(marker,"pending");
       var native=Task.Run(()=>{
          try{Compile(file,n);}
          catch{File.WriteAllText(marker,"failed");throw;}
          File.Delete(marker);
       });
       Exception failure=null;
       try{Render(file,n,mode,marker);Status(-2,"0");}catch(Exception e){failure=e;}
       try{native.GetAwaiter().GetResult();}finally{if(File.Exists(marker))File.Delete(marker);}
       if(failure!=null)throw failure;
    }
    if(!launch){
       var cfg=Settings();
       string last=Path.Combine(store,"LastGame.txt");
       string[] installed=File.Exists(last)?File.ReadAllLines(last):new string[0];
       bool changed=installed.Length!=2||installed[1]!=mode.ToString();
       if(changed||!cfg.ContainsKey("hd_textures")||mode==2)cfg["hd_textures"]=mode==2?"0":"1";
       if(changed||!cfg.ContainsKey("hd_movies")||mode!=0)cfg["hd_movies"]=mode==0?"1":"0";
       Save(cfg);
       Commit("LastGame.txt",new[]{file,mode.ToString()});
    }
    Inferno.Ensure(file,n,Status); if(mode!=2)Inferno.SeedMenuHints();
    Status(100,labels[n]+"  ·  Ready to play");
    if(launch){
       var start=new ProcessStartInfo(Match.Runtime(),"--play "+Arg(file)){WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true};
       if(mode==2){start.EnvironmentVariables.Remove("YKW3_PACKS");start.EnvironmentVariables["YKW3_ORIGINAL"]="1";}
       else{start.EnvironmentVariables.Remove("YKW3_ORIGINAL");start.EnvironmentVariables["YKW3_PACKS"]=Path.Combine(root,"Assets");}
       StartOptions(start,recovery);
       using(var match=Match.Create(start,n)) using(var engine=Process.Start(start))
       using(var presence=DiscordPresence.Start(store,engine.Id,n)){
         engine.WaitForExit();
         CheckGameExit(engine.ExitCode);
       }
    }
    return n;
 }
 static string Python(){
    string dir=Path.Combine(root,"Runtime"),target=Path.Combine(dir,"Python");
    string archive=Path.Combine(dir,"python.zip"),exe=Path.Combine(target,"python.exe");
    const string sha="df901e84a896ff1ee720ad03377e0c8d8c2244fda79808aeeaff6316df1cb75c";
    if(File.Exists(exe)&&File.Exists(Path.Combine(target,"python314.dll"))&&File.Exists(exe+".sha256")&&File.ReadAllText(exe+".sha256")==Hash(exe))return exe;
    Directory.CreateDirectory(dir);
    if(!File.Exists(archive)||Hash(archive)!=sha){
       Status(27,"Downloading the portable renderer runtime");
       ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
       using(var w=new WebClient())w.DownloadFile("https://www.python.org/ftp/python/3.14.6/python-3.14.6-embed-amd64.zip",archive);
    }
    if(Hash(archive)!=sha)throw new IOException("Runtime download verification failed. Please retry.");
    if(Directory.Exists(target))Directory.Move(target,target+"-previous-"+DateTime.Now.Ticks);
    System.IO.Compression.ZipFile.ExtractToDirectory(archive,target);
    File.WriteAllText(exe+".sha256",Hash(exe));
    return exe;
 }
 internal static bool CanCompact(){
    return Directory.Exists(Path.Combine(root,"Assets","Common")) &&
        File.Exists(Path.Combine(root,"Runtime","Python","python.exe")) &&
        Directory.Exists(Path.Combine(root,"Runtime","Packages","zstandard"));
 }
 internal static void CompactHD(){Render("",0,0,"",true);}
 static void Render(string file,int n,int mode,string marker,bool compact=false){
    if(compact&&!CanCompact())throw new IOException("HD tools are not installed.");
    var start=new ProcessStartInfo(Python(),"-B -u -X utf8 "+Arg(Path.Combine(root,"Builder","entry.py"))+(compact?" --compact-hd":mode==1?" --textures":"")){
       WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true,RedirectStandardError=true,RedirectStandardOutput=true,StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
    var env=start.EnvironmentVariables;
    env["Y3_LANGUAGE"]=ids[n];env["Y3_WORK"]=Path.Combine(store,"Work",ids[n]);env["Y3_PACK"]=Path.Combine(root,"Assets");
    env["Y3_PENDING_CODE"]=marker;env["Y3_ROM"]=file;env["Y3_CODE"]=Module(n);
    int current=27;
    string certificate=null;
    using(var p=new Process()){
      p.StartInfo=start;
      p.OutputDataReceived+=(sender,e)=>{
        var s=e.Data;if(String.IsNullOrEmpty(s))return;
        int pos=s.IndexOf(' '),k;
        if(s.StartsWith("#certificate ")){
          certificate=s.Substring(13);
        }else if(s.StartsWith("#eta ")){
          var parts=s.Split(' ');
          if(parts.Length==3&&Int32.TryParse(parts[2],out k)&&k>=0)
             Status(parts[1]=="download"?-3:-2,parts[2]);
        }else if(s[0]=='@' &&pos>1&&int.TryParse(s.Substring(1,pos-1),out k)){
          current=k;Status(k,s.Substring(pos+1));
        }else if(s.StartsWith("Building ")||s.Contains(".yhd ")&&s.Contains(" / ")||s.StartsWith("Decoder ")||s.Contains("frames/s")||s.StartsWith("Indexing ")||s.StartsWith("Checking native")||s.StartsWith("Real-ESRGAN")){
          Status(current,s);
        }else lock(gate)File.AppendAllText(Path.Combine(store,"Build.log"),s+Environment.NewLine);
      };
      p.Start();p.BeginOutputReadLine();string error=p.StandardError.ReadToEnd();p.WaitForExit();
      if(error.Length>0)lock(gate)File.AppendAllText(Path.Combine(store,"Build.log"),error+Environment.NewLine);
      if(p.ExitCode!=0 && compact)throw new Exception("HD compression stopped. Check Data\\Build.log before retrying.");
      if(p.ExitCode!=0 && certificate!=null)throw new Exception("HD download blocked by a certificate error.\n"+certificate+
        "\n\nSync the Windows clock, check your network, then retry. Completed downloads and the game module are kept.");
      if(p.ExitCode!=0)throw new Exception("HD build paused. See Data\\Build.log for details. Restart to resume completed packs.");
    }
 }
 [System.Runtime.InteropServices.DllImport("user32.dll")]
 static extern bool SetProcessDPIAware();
 internal static void OpenFolder(){
    try{
       string path=Path.Combine(root,"Launcher.exe");
       Process.Start(new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe"),"/select,"+Arg(path)){UseShellExecute=true});
    }catch(Exception e){MessageBox.Show("Game folder\n"+root+"\n"+e.Message);}
 }
 [STAThread] static int Main(string[] args){
    try{
      Directory.SetCurrentDirectory(root);
      if(args.Length==4&&args[0]=="--pad-icons"){
         PadArt.Build(args[1],Int64.Parse(args[2],System.Globalization.CultureInfo.InvariantCulture),args[3]);return 0;
      }
      Directory.CreateDirectory(store);
      FileStream handle;
      try{handle=File.Open(Path.Combine(store,"Setup.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None);}
      catch(IOException){throw new IOException("Another setup or game session is already running.");}
      using(handle){
        if(args.Length>=2&&args[0]=="--prepare"){Prepare(args[1],-1,args.Contains("--textures")?1:args.Contains("--original")?2:0,false);return 0;}
        SetProcessDPIAware();
        var app=new Application();
        app.ShutdownMode=ShutdownMode.OnExplicitShutdown;
        string version;
        if(Startup.Check(args,out version)){
            string path=System.Reflection.Assembly.GetExecutingAssembly().Location;
            handle.Dispose();
            Process.Start(new ProcessStartInfo(path,"--updated"){WorkingDirectory=root,UseShellExecute=false});
            return 0;
        }
        app.ShutdownMode=ShutdownMode.OnLastWindowClose;
        Profil profile=new Profil();
        bool builder=Path.GetFileNameWithoutExtension(System.Reflection.Assembly.GetExecutingAssembly().Location).Equals("Builder",StringComparison.OrdinalIgnoreCase);
        var form=builder||profile.Selection<0?new Fenetre(profile,true):new Fenetre(profile);
        form.Title+=version;
        app.Run(form);
        if(!form.Built && !form.SwitchPage)return 0;
        builder=form.SwitchPage;
        if(builder)args=new[]{"--builder"};
        else args=new[]{"--configure"};
      }
      bool completed=args[0]=="--configure";
      if(completed)OpenFolder();
      var exe=Path.Combine(root,completed?"Launcher.exe":"Builder.exe");
      Process.Start(new ProcessStartInfo(exe,args[0]){WorkingDirectory=root,UseShellExecute=false});
      return 0;
    }catch(Exception e){
      if(Directory.Exists(store))try{File.AppendAllText(Path.Combine(store,"Build.log"),e.ToString());}catch{}
      if(!args.Contains("--prepare"))MessageBox.Show(e.Message,"PC Builder",MessageBoxButton.OK,MessageBoxImage.Error);
      return 1;
    }
 }
}

