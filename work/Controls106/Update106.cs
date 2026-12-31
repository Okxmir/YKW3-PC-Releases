using System;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Linq;
using System.Net;
class Update106 {
 const BindingFlags flags=BindingFlags.NonPublic|BindingFlags.Instance;
 static int Main(string[] args){
    ServicePointManager.SecurityProtocol|=SecurityProtocolType.Tls12;
    string folder=args[0],source=args[1],target=args[2];
    bool live=args[3]=="live";
    ZipFile.ExtractToDirectory(Path.Combine(source,"YKW3-PC-Builder.zip"),folder);
    var exe=Assembly.Load(File.ReadAllBytes(Path.Combine(folder,"Launcher.exe")));
    var t=exe.GetType("Updater");
    var get=t.GetMethod("Download",BindingFlags.NonPublic|BindingFlags.Static);
    int parts=0;
    Func<string,int,byte[]> fetch=(path,n)=>{
      Console.WriteLine(path);
      if(path.EndsWith(".zip"))parts++;
      var local=File.ReadAllBytes(Path.Combine(target,Path.GetFileName(path)));
      if(!live)return local;
      var actual=(byte[])get.Invoke(null,new object[]{path,n});
      if(!actual.SequenceEqual(local))throw new Exception("Remote bytes differ");
      return actual;
    };
    var instance=Activator.CreateInstance(t,flags,null,new object[]{folder,fetch,new Action<string,int>((s,n)=>{})},null);
    string[] keep={"Data/games/save.dat","Assets/example.yhd","Data/modules/installed.dll","Data/settings.ini","Data/DiscordPresence.txt"};
    foreach(string file in keep){string path=Path.Combine(folder,file);Directory.CreateDirectory(Path.GetDirectoryName(path)); File.WriteAllText(path,"keep");}
    t.GetMethod("Recover",flags).Invoke(instance,null);
    var old=t.GetField("Current",flags).GetValue(instance).ToString();
    var next=t.GetMethod("Newer",flags).Invoke(instance,new object[]{fetch("latest/download/Update.txt",65536)});
    if(next==null)throw new Exception("Missing version");
    t.GetMethod("Install",flags).Invoke(instance,new object[]{next});
    var now=t.GetField("Current",flags).GetValue(instance).ToString();
    if(now!="1.0.6" || (old=="1.0.5" && parts!=1))throw new Exception("version or component mismatch");
    foreach(string f in keep)if(File.ReadAllText(Path.Combine(folder,f))!="keep")throw new Exception("Files changed");
    using(var z=ZipFile.OpenRead(Path.Combine(target,"YKW3-PC-Builder.zip")))foreach(var e in z.Entries){
       using(var m=new MemoryStream()){using(var s=e.Open()){s.CopyTo(m);}if(!m.ToArray().SequenceEqual(File.ReadAllBytes(Path.Combine(folder,e.FullName))))throw new Exception(e.FullName);}
    }
    Console.WriteLine(old+" -> "+now+" OK, "+parts+" zip(s); installed files match; user files preserved");
    return 0;
 }
}

