using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

// Called only while holding Data/Setup.lock, before loading the game.
internal sealed class Updater {
    internal const string Source="https://github.com/Okxmir/YKW3-PC-Releases/releases/";
    const string Index="Update.txt", Sums="SHA256SUMS.txt";
    const int MaxIndex=65536, MaxZip=32*1024*1024;
    static readonly string[] Groups={"Launcher","Engine","Tools"};
    static readonly StringComparer Names=StringComparer.Ordinal;
    readonly string root, work, pending;
    readonly Func<string,int,byte[]> fetch;
    readonly Action<string,int> progress;
    internal Version Current=new Version(1,0,0);
    internal Updater(string folder,Func<string,int,byte[]> read,Action<string,int> report){
        root=Path.GetFullPath(folder);
        work=Path.Combine(root,".Updates");
        pending=Path.Combine(work,"Pending.txt");
        fetch=read; progress=report;
    }
    static void Check(bool ok){
        if(!ok)throw new InvalidDataException("Invalid update package.");
    }
    static string Hash(byte[] bytes){
        using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    static string Group(string file){
        if(file=="Launcher.exe"||file=="Builder.exe")return "Launcher";
        return file=="Engine.exe"?"Engine":"Tools";
    }
    internal static byte[] Download(string path,int limit){
        var request=(HttpWebRequest)WebRequest.Create(Source+path);
        request.UserAgent="YKW3-PC-Launcher/1";
        request.Timeout=limit==MaxIndex?2500:15000;
        request.ReadWriteTimeout=request.Timeout;
        request.MaximumAutomaticRedirections=6;
        request.CachePolicy=new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        using(var response=(HttpWebResponse)request.GetResponse()){
            Check(response.ResponseUri.Scheme=="https" && response.StatusCode==HttpStatusCode.OK && response.ContentLength<=limit);
            using(var input=response.GetResponseStream())return Read(input,limit);
        }
    }
    static byte[] Read(Stream input,int limit){
        using(var dst=new MemoryStream()){
            var buf=new byte[65536];int count;
            while((count=input.Read(buf,0,buf.Length))>0){
                Check(dst.Length+count<=limit);
                dst.Write(buf,0,count);
            }
            return dst.ToArray();
        }
    }
    internal sealed class Release {
        internal readonly Version Version;
        internal readonly byte[] Bytes;
        internal readonly Dictionary<string,int> Size=new Dictionary<string,int>();
        internal readonly Dictionary<string,string> Zips=new Dictionary<string,string>();
        internal readonly SortedDictionary<string,string> Files=new SortedDictionary<string,string>(Names);
        internal Release(byte[] raw){
            Check(raw.Length<=MaxIndex);
            int i=Array.IndexOf(raw,(byte)10);Check(i>0 && i<1024);
            var sig=Convert.FromBase64String(Encoding.ASCII.GetString(raw,0,i));
            byte[] body=raw.Skip(i+1).ToArray();
            using(var rsa=new RSACryptoServiceProvider(new CspParameters(24))){
                rsa.PersistKeyInCsp=false;
                rsa.FromXmlString(Trust.RSA);
                Check(rsa.VerifyData(body,"SHA256",sig));
            }
            var lines=Encoding.ASCII.GetString(body).TrimEnd('\n').Split('\n');
            Check(lines.Length>6 && Regex.IsMatch(lines[0],@"^YKW3-UPDATE-1 [0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}$"));
            Version=new Version(lines[0].Split(' ')[1]);
            for(int j=0;j<Groups.Length;j++){
                var a=lines[j+1].Split(' ');
                Check(a.Length==3 && a[0]==Groups[j] && Regex.IsMatch(a[2],"^[0-9a-f]{64}$"));
                Size[a[0]]=Int32.Parse(a[1]);Check(Size[a[0]]>0 && Size[a[0]]<=MaxZip);
                Zips[a[0]]=a[2];
            }
            var allowed=new HashSet<string>(Approved.Files,Names);
            foreach(string line in lines.Skip(4)){
                var a=line.Split(' ');
                Check(a.Length==3 && allowed.Remove(a[2]) && a[0]==Group(a[2]) && Regex.IsMatch(a[1],"^[0-9a-f]{64}$"));
                Files.Add(a[2],a[1]);
            }
            Check(allowed.Count==0 && Files["Builder.exe"]==Files["Launcher.exe"]);
            Bytes=raw;
        }
        internal byte[] Checksums(){
            return Encoding.ASCII.GetBytes(String.Concat(Files.Select(x=>x.Value+"  "+x.Key+"\n"))+Hash(Bytes)+"  "+Index+"\n");
        }
    }
    static void Plain(string path){
        if(Directory.Exists(path)||File.Exists(path))Check((File.GetAttributes(path)&FileAttributes.ReparsePoint)==0);
    }
    string Local(string name){
        var path=Path.Combine(root,name);
        Plain(Path.GetDirectoryName(path));Plain(path);
        return path;
    }
    internal void Recover(){
        Plain(work);Plain(pending);
        if(File.Exists(pending)){
            var id=File.ReadAllText(pending);
            Check(Regex.IsMatch(id,@"\A[a-f0-9]{32}\z"));
            string dir=Path.Combine(work,id);
            Plain(dir);
            var release=new Release(File.ReadAllBytes(Path.Combine(dir,"signed")));
            Restore(dir,release);
        }
        if(File.Exists(Local(Index))){
            var local=new Release(File.ReadAllBytes(Local(Index)));
            if(local.Version>Current)Current=local.Version;
        }
    }
    static string Token(string name){return name.Replace('/','_');}
    static void Write(string path,byte[] bytes){
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            f.Write(bytes,0,bytes.Length);f.Flush(true);
        }
    }
    static void Swap(string temp,string target){
        if(File.Exists(target))File.Replace(temp,target,null);
        else File.Move(temp,target);
    }
    void Restore(string dir, Release release){
        foreach(var name in release.Files.Keys.Concat(new[]{Sums,Index})){
            string src=Path.Combine(dir,"old-"+Token(name)),dst=Local(name);
            if(File.Exists(src)){
                Plain(src);
                if(File.Exists(dst) && Kit.Hash(dst)==Kit.Hash(src))continue;
                string temp=Path.Combine(dir,Guid.NewGuid().ToString("N"));
                File.Copy(src,temp);Swap(temp,dst);
            }else if(File.Exists(src+".absent")&&File.Exists(dst)){
                var expected=name==Index?Hash(release.Bytes):name==Sums?Hash(release.Checksums()):release.Files[name];
                Check(Kit.Hash(dst)==expected);
                File.Delete(dst);
            }
        }
        File.Delete(pending);
    }
    internal Release Newer(byte[] manifest){
        var release=new Release(manifest);
        return release.Version>Current?release:null;
    }
    internal void Install(Release release){
        Check(release.Version>Current);
        Plain(work);
        Directory.CreateDirectory(work);
        string id=Guid.NewGuid().ToString("N"),dir=Path.Combine(work,id);
        Directory.CreateDirectory(dir);
        var changes=new List<string>();
        var paths=new List<string>();
        Action<string,byte[]> stage=(name,bytes)=>{
            string path=Path.Combine(dir,"new-"+Token(name));
            Write(path,bytes); paths.Add(path);changes.Add(name);
        };
        try{
            int step=0;
            foreach(string group in Groups){
                var missing=new HashSet<string>(release.Files.Keys.Where(k=>Group(k)==group &&
                    (!File.Exists(Local(k))||Kit.Hash(Local(k))!=release.Files[k])),Names);
                step+=22;
                if(missing.Count==0)continue;
                progress("Downloading "+group,step);
                int size=release.Size[group];
                byte[] zip=fetch("download/v"+release.Version+"/"+group+".zip",size);
                Check(zip.Length==size && Hash(zip)==release.Zips[group]);
                using(var archive=new ZipArchive(new MemoryStream(zip),ZipArchiveMode.Read)){
                    var expected=new HashSet<string>(release.Files.Keys.Where(k=>Group(k)==group),Names);
                    long total=0;
                    foreach(var entry in archive.Entries){
                        string name=entry.FullName;
                        Check(expected.Remove(name) && entry.Length<=MaxZip && (total+=entry.Length)<=2L*MaxZip);
                        if(!missing.Remove(name))continue;
                        using(var s=entry.Open()){
                            var bytes=Read(s,(int)entry.Length);
                            Check(Hash(bytes)==release.Files[name]);
                            stage(name,bytes);
                        }
                    }
                    Check(expected.Count==0 && missing.Count==0);
                }
            }
            progress("Checking files",78);
            stage(Sums,release.Checksums());stage(Index,release.Bytes);
            string signed=Path.Combine(dir,"signed");Write(signed,release.Bytes);paths.Add(signed);
            foreach(var name in changes){
                string old=Path.Combine(dir,"old-"+Token(name)),dest=Local(name);
                Directory.CreateDirectory(Path.GetDirectoryName(dest));
                if(File.Exists(dest))File.Copy(dest,old);
                else {old+=".absent";Write(old,new byte[0]);}
                paths.Add(old);
            }
            progress("Installing update",90);
            string ready=Path.Combine(dir,"ready");
            Write(ready,Encoding.ASCII.GetBytes(id)); File.Move(ready,pending);
            try{
                foreach(var name in changes){
                    string tmp=Path.Combine(dir,"new-"+Token(name));
                    Swap(tmp,Local(name));
                }
                foreach(var kv in release.Files)Check(Kit.Hash(Local(kv.Key))==kv.Value);
                File.Delete(pending);
                Current=release.Version;
            }catch{Restore(dir,release);throw;}
        }finally{
            if(!File.Exists(pending)){
                try{foreach(var p in paths)File.Delete(p);Directory.Delete(dir,false);}catch(IOException){}catch(UnauthorizedAccessException){}
            }
        }
    }
}
