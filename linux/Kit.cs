using System.Diagnostics;
using System.Security.Cryptography;
using System.Text;
using System.Runtime.InteropServices;

internal static class Kit {
    public static readonly string root=AppContext.BaseDirectory;
    public static readonly string home=Path.Combine(Environment.GetEnvironmentVariable("XDG_DATA_HOME") is string d && Path.IsPathFullyQualified(d)
        ? d : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),".local","share"),"ykw3");
    public static readonly string store=Path.Combine(home,"Data");
    public static readonly string[] ids=["en","fr","de","it","es"];
    public static readonly string[] labels=["English","French","German","Italian","Spanish"];
    public static readonly string assets=Path.Combine(home,"Assets");
    public static string AssetPath => Environment.GetEnvironmentVariable("YKW3_PACKS") is string s && Path.IsPathFullyQualified(s) ? s : assets;
    public static string Last => File.Exists(Data("LastGame.txt")) ? File.ReadLines(Data("LastGame.txt")).FirstOrDefault()??"" : "";
    public static string Data(string name)=>Path.Combine(store,name);
    public static string Hash(string path) {
        using var file=File.OpenRead(path);
        return Convert.ToHexStringLower(SHA256.HashData(file));
    }
    // Shared verified cartridge catalogue.
 internal static string[] sums={"a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994","8259aa5bec696ac8815dcc7f9b62bd18c63ba13e6b2826a268fe63ff0ab23b58","4f2e0611274913984577affdae5496b42c51c7ac53190d73a76680e77e2e041e","5bfb59adb94d8b7fe9e7243c14f1d5314322338741c571f994c7cac351116ea4","a8619b2e04464619aa0eac6873d5edaa826aad573434f1a499d902aea9341ad8"};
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

    public static string Module(int n)=>Data("modules/yw3_eur_"+ids[n]+".so");
    public static void Atomic(string path,string content) {
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        var tmp=path+"."+Guid.NewGuid().ToString("N");
        File.WriteAllText(tmp,content);
        File.Move(tmp,path,true);
    }
    public static readonly Dictionary<string,string> Defaults=new(){
        ["fullscreen"]="1",["frame_interpolation"]="1",["vsync"]="1",["gpu_renderer"]="1",["resolution"]="5",
        ["single_screen"]="1",["widescreen"]="1",["hd_focus"]="1",["fusion"]="1",["smooth_edges"]="1",
        ["hud_size"]="100",["camera_zoom"]="100",["check_updates"]="0",["online"]="0",["ai_upscale"]="0",
        ["show_launcher"]="0",["volume"]="100",["window_height"]="1080",["hd_textures"]="1",["hd_movies"]="1"
    };
    public static Dictionary<string,string> Settings(){
        var result=new Dictionary<string,string>(Defaults);
        if(File.Exists(Data("settings.ini")))foreach(var line in File.ReadLines(Data("settings.ini"))){
            var pair=line.Split('=',2);
            if(pair.Length==2)result[pair[0]]=pair[1];
        }
        return result;
    }
    public static void Save(Dictionary<string,string> cfg) =>
        Atomic(Data("settings.ini"),string.Join('\n',cfg.Select(x=>x.Key+"="+x.Value))+"\n");

    public static ProcessStartInfo Command(string dir,string exe,params string[] args){
        var info=new ProcessStartInfo(exe){UseShellExecute=false,WorkingDirectory=dir};
        foreach(var arg in args)info.ArgumentList.Add(arg);
        return info;
    }
    static void Run(string cwd,string exe,params string[] args) {
        var info=Command(cwd,exe,args);
        info.RedirectStandardError=true;
        using var p=Process.Start(info);
        var errors=p.StandardError.ReadToEnd();
        p.WaitForExit();
        if(p.ExitCode!=0){
            File.AppendAllText(Data("Build.log"),errors+"\n");
            throw new IOException(Path.GetFileName(exe)+" failed. See Data/Build.log.\n"+errors[..Math.Min(140,errors.Length)]);
        }
    }
    static string Compiler(){
        foreach(var name in new[]{"clang","gcc","cc"})
            foreach(var dir in new[]{"/usr/bin","/usr/local/bin","/bin"})
                if(File.Exists(Path.Combine(dir,name)))return Path.Combine(dir,name);
        throw new IOException("Install Clang or GCC and the C development headers to build your cartridge.");
    }
    public static bool IsElf(string path) {
        if(!File.Exists(path))return false;
        using var f=File.OpenRead(path);
        Span<byte> header=stackalloc byte[20];
        return f.Read(header)==20 && header[..6].SequenceEqual(new byte[]{127,69,76,70,2,1}) && header[18]==62 && header[19]==0;
    }
    static void Compile(string rom,int n,Action<int,string> report){
        var sdk=Path.Combine(root,"sdk");
        var module=Module(n);
        string Tool(string name)=>Path.Combine(root,"tools",name);
        var tools=new[]{Tool("ctrx"),Tool("recomp")}.Concat(Directory.GetFiles(sdk).OrderBy(x=>x,StringComparer.Ordinal));
        var signature=Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes("linux-pic-v1"+sums[n]+string.Concat(tools.Select(Hash)))));
        var receipt=module+".sha256";
        if(IsElf(module)&&File.Exists(receipt)&&File.ReadAllText(receipt)==signature+" "+Hash(module))return;
        var cc=Compiler();
        var tmp=Data("Work/"+ids[n]+"-"+signature[..16]);
        Directory.CreateDirectory(tmp);
        Directory.CreateDirectory(Path.GetDirectoryName(module));
        report(9,"Reading cartridge code");
        Run(tmp,Tool("ctrx"),"--code-only",rom,"source");
        report(14,"Translating ARM functions");
        Run(tmp,Tool("recomp"),"emit","source","c");
        var files=Directory.GetFiles(Path.Combine(tmp,"c"),"*.c").Concat(Directory.GetFiles(sdk,"*.c")).OrderByDescending(f=>new FileInfo(f).Length).ToArray();
        if(files.Length!=125 || File.ReadLines(Path.Combine(tmp,"c","funcs.h")).Count(x=>x.StartsWith("void f_"))!=38741)
            throw new IOException("Incomplete cartridge translation.");
        int done=0;
        var objects=files.Select(f=>Path.GetFileNameWithoutExtension(f)+".o").ToArray();
        var gate=new object();
        var limit=(int)Math.Clamp(GC.GetGCMemoryInfo().TotalAvailableMemoryBytes/(2L<<30),1,8);
        Parallel.For(0,files.Length,new ParallelOptions{MaxDegreeOfParallelism=Math.Min(limit,Math.Max(1,Environment.ProcessorCount/2))},i=>{
            var obj=Path.Combine(tmp,objects[i]);
            var stamp=obj+".sha256";
            if(!File.Exists(stamp)||!File.Exists(obj)||File.ReadAllText(stamp)!=Hash(obj)){
                Run(tmp,cc,"-c","-std=gnu17","-fPIC","-fvisibility=hidden","-O1","-g0","-ffp-contract=off","-fwrapv","-w","-I"+sdk,"-Ic",files[i],"-o",obj);
                Atomic(stamp,Hash(obj));
            }
            lock(gate){done++;report(15+done*68/files.Length,$"Compiling for Linux  路  {done} / {files.Length}");}
        });
        report(84,"Linking native game module");
        Run(tmp,cc,["-shared","-Wl,-z,defs","-s","-o","game.so",..objects,"-lm"]);
        var built=Path.Combine(tmp,"game.so");
        if(!IsElf(built)||new FileInfo(built).Length<1000000)throw new IOException("Incomplete Linux module.");
        File.Move(built,module,true);
        Atomic(receipt,signature+" "+Hash(module));
    }

    public static int Prepare(string input,Action<int,string> report){
        var rom=Path.GetFullPath(input);
        if(rom.IndexOfAny(['\r','\n'])>=0)throw new IOException("Choose a cartridge without line breaks in the path.");
        int n=Detect(rom);
        var f=new FileInfo(rom);
        var id=rom+"|"+f.Length+"|"+f.LastWriteTimeUtc.Ticks+"\n"+sums[n];
        if(!File.Exists(Data("Cartridge.txt"))||File.ReadAllText(Data("Cartridge.txt"))!=id){
            report(2,"Verifying "+labels[n]+" cartridge");
            if(Hash(rom)!=sums[n])throw new IOException("Cartridge checksum mismatch. Use a supported unmodified European dump.");
            Atomic(Data("Cartridge.txt"),id);
        }
        Compile(rom,n,report);
        Inferno.Ensure(rom,n,report);
        if(Directory.Exists(AssetPath))Inferno.SeedMenuHints();
        Atomic(Data("LastGame.txt"),rom+"\n");
        report(100,labels[n]+"  路  Ready");
        return n;
    }

    public static void Play(string rom,int n,bool safe,Action<int,string> report){
        var start=Command(home,Path.Combine(root,"Engine"),"--play",Path.GetFullPath(rom));
        start.Environment["YKW3_DATA"]=store;
        start.Environment.Remove("YKW3_ORIGINAL");
        if(Directory.Exists(AssetPath))start.Environment["YKW3_PACKS"]=AssetPath;
        else start.Environment["YKW3_ORIGINAL"]="1";
        if(safe){start.Environment["YKW3_SAFE_START"]="1";start.Environment["YKW3_SERIAL_TEXTURES"]="1";}
        using var match=Match.Create(start,n);
        using var process=Process.Start(start);
        report(100,"Game running");
        process.WaitForExit();
        if(process.ExitCode!=0)throw new IOException($"Game exited with code {process.ExitCode}. See Data/Logs.");
    }
}
