// Private cartridge expansion. Called from Kit.Prepare inside the launcher's
// existing Setup.lock. The engine, native modules and HD receipts are untouched.
using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;

internal static partial class Inferno {
    // Prefetch hints only. Do not copy machine-specific SSD paths or replace a player's list.
    internal static void SeedMenuHints() {
        string path=Path.Combine(Kit.store,"WarmUI.txt");
        if(File.Exists(path))return;
        try {
            using(var src=typeof(Inferno).Assembly.GetManifestResourceStream("MenuTextureHints")){
                if(src==null)return;
                using(var dst=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None))
                    src.CopyTo(dst);
            }
        } catch(IOException) {
            // Optional cache. Another instance may have created the file.
        } catch(UnauthorizedAccessException) {
            // A read-only profile can still use demand loading.
        }
    }
    sealed class Patch {
        internal readonly string FileName, Resource, Digest, CompressedHash;
        internal readonly long Offset, SourceBytes, ResultBytes;
        internal Patch(string file,string id,long offset,long before,long after,string sha,string packed) {
            FileName=file; Resource=id; Offset=offset; SourceBytes=before;
            ResultBytes=after; Digest=sha; CompressedHash=packed;
        }
    }

    static string Hex(byte[] value) {
        return BitConverter.ToString(value).Replace("-","").ToLowerInvariant();
    }
    static void Check(bool ok) {
        if(!ok)throw new InvalidDataException("Infinite Inferno data did not pass verification. No existing game files were replaced.");
    }
    static void RejectLink(string path) {
        if ((File.Exists(path) || Directory.Exists(path)) &&
              (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)
            throw new IOException("Infinite Inferno cannot write through a link in Data/mods. Check "+path);
    }
    static string Stamp(string dir,Patch[] patches) {
        return String.Join("\n",new[]{"Y3-LIMBES-2"}.Concat(patches.Select(p=>{
            string path=Path.Combine(dir,p.FileName);
            RejectLink(path);
            var stat=new FileInfo(path);
            Check(stat.Exists && stat.Length==p.ResultBytes);
            return p.FileName+"|"+p.Digest+"|"+stat.Length+"|"+stat.LastWriteTimeUtc.Ticks;
        })));
    }

    static byte[] Compressed(Patch patch) {
        string key="Inferno."+patch.Resource+".gz";
        using(var stream=typeof(Inferno).Assembly.GetManifestResourceStream(key)){
            Check(stream!=null && stream.Length>0 && stream.Length<24*1024*1024);
            using(var buf=new MemoryStream()) {
                stream.CopyTo(buf);
                var packed=buf.ToArray();
                using(var sha=SHA256.Create())Check(Hex(sha.ComputeHash(packed))==patch.CompressedHash);
                return packed;
            }
        }
    }
    static void Expand(string stage,Patch p,FileStream input,byte[] buffer,Action<long> onBytes) {
        Check(p.Offset>0 && p.SourceBytes>0 && p.SourceBytes<=input.Length-p.Offset);
        using(var gz=new GZipStream(new MemoryStream(Compressed(p),false),CompressionMode.Decompress))
        using(var data=new BinaryReader(gz,Encoding.ASCII))
        using(var sha=SHA256.Create())
        using(var target=new FileStream(Path.Combine(stage,p.FileName),FileMode.CreateNew,
                                        FileAccess.Write,FileShare.None,1024*1024,FileOptions.SequentialScan)){
            Check(Encoding.ASCII.GetString(data.ReadBytes(8))=="Y3LIMB02");
            Check(data.ReadInt64()==p.SourceBytes && data.ReadInt64()==p.ResultBytes);
            Check(Hex(data.ReadBytes(32))==p.Digest);
            long count=0;
            while(true) {
                int op=data.ReadInt32();
                if(op==0)break;
                long length=Math.Abs((long)op);
                Check(length<=p.ResultBytes-count);
                if(op<0) {
                    long pos=data.ReadInt64();
                    Check(pos>=0 && pos<=p.SourceBytes-length);
                    input.Position=p.Offset+pos;
                }
                Stream source=op<0?(Stream)input:gz;
                while(length>0) {
                    int got=source.Read(buffer,0,(int)Math.Min(length,buffer.Length));
                    if(got<1)throw new EndOfStreamException("An Infinite Inferno patch stream ended early.");
                    sha.TransformBlock(buffer,0,got,buffer,0);
                    target.Write(buffer,0,got);
                    length-=got; count+=got; onBytes(got);
                }
            }
            Check(count==p.ResultBytes && gz.ReadByte()==-1);
            sha.TransformFinalBlock(new byte[0],0,0);
            Check(Hex(sha.Hash)==p.Digest);
            target.Flush(true);
        }
    }

    const string Receipt="InfiniteInferno.txt";
    const string Conflict="An existing mod uses this cartridge's RomFS folder. Infinite Inferno left it intact. Back up your mod before changing it.";
    static bool OnlyPair(string dir,Patch[] patches) {
        var owned=new HashSet<string>(patches.Select(p=>p.FileName),StringComparer.OrdinalIgnoreCase);
        return Directory.GetFileSystemEntries(dir).All(f=>owned.Remove(Path.GetFileName(f)) && File.Exists(f))
               && owned.Count==0;
    }
    static bool SameFiles(string dir,Patch[] patches) {
        foreach(var p in patches) {
            var path=Path.Combine(dir,p.FileName);
            RejectLink(path);
            if(!File.Exists(path) || new FileInfo(path).Length!=p.ResultBytes || Kit.Hash(path)!=p.Digest)
                return false;
        }
        return true;
    }
    static bool Owns(string dir,string token,Patch[] patches) {
        if(!Directory.Exists(dir)||!OnlyPair(dir,patches))return false;
        string[] lines=token.Split('\n');
        if(lines.Length!=3||lines[0]!="Y3-LIMBES-2")return false;
        for(int i=0;i<2;++i) {
            var a=lines[i+1].Split('|');
            if(a.Length!=4||a[0]!=patches[i].FileName||a[1].Length!=64)return false;
            string file=Path.Combine(dir,a[0]);
            RejectLink(file);
            if(Kit.Hash(file)!=a[1])return false;
        }
        return true;
    }

    internal static void Ensure(string cartridge,int game,Action<int,string> status) {
        Check(game>=0 && game<5);
        var patches=ForEdition(game);
        string id=(0x00040000001d6800UL+256UL*(ulong)game).ToString("x16");
        string mods=Path.Combine(Kit.store,"mods");
        string root=Path.Combine(mods,id);
        string dir=Path.Combine(root,"romfs"), note=Path.Combine(root,Receipt);
        foreach(var path in new[]{mods,root,dir,note})RejectLink(path);
        string prior=File.Exists(note)?File.ReadAllText(note):"";
        bool present=Directory.Exists(dir);
        bool hasData=present && Directory.EnumerateFileSystemEntries(dir).Any();
        bool adopt=false;
        if(hasData) {
            bool correctSize=patches.All(p=>{
                var fi=new FileInfo(Path.Combine(dir,p.FileName));
                return fi.Exists && fi.Length==p.ResultBytes;
            });
            if(correctSize && prior==Stamp(dir,patches)) {
                status(99,"Infinite Inferno  ·  Ready");
                return;
            }
            status(98,"Checking Infinite Inferno files");
            adopt=correctSize && SameFiles(dir,patches);
            // Do not touch unrelated archives, directories, or mod files.
            if(!adopt && !Owns(dir,prior,patches))throw new IOException(Conflict);
        }
        if(File.Exists(note) && !prior.StartsWith("Y3-LIMBES-2\n",StringComparison.Ordinal))
            throw new IOException(Conflict);
        Directory.CreateDirectory(root);
        string suffix=Guid.NewGuid().ToString("N");
        string stage=Path.Combine(root,".building-"+suffix);
        string backup=Path.Combine(root,".previous-"+suffix);
        string newNote=Path.Combine(root,".receipt-"+suffix);
        bool oldMoved=false,activated=false;
        try {
            if(!adopt) {
                long total=patches.Sum(p=>p.ResultBytes);
                string volume=Path.GetPathRoot(root);
                if(volume.Length==3 && new DriveInfo(volume).AvailableFreeSpace<total+64L*1024*1024)
                    throw new IOException("Free at least 2 GB on the game drive for Infinite Inferno. Your HD packs are already installed.");
                Directory.CreateDirectory(stage);
                var buf=new byte[4*1024*1024];
                int last=-1;long done=0;
                status(98,"Installing Infinite Inferno from local files");
                using(var input=new FileStream(cartridge,FileMode.Open,FileAccess.Read,FileShare.Read,65536)){
                    foreach(var p in patches)
                        Expand(stage,p,input,buf,amount=>{
                            done+=amount;
                            int pct=(int)(100L*done/total);
                            if(pct/5>last) {
                                last=pct/5;
                                status(98,"Infinite Inferno  ·  "+pct+"%");
                            }
                        });
                }
                Check(done==total);
            }
            File.WriteAllText(newNote,Stamp(adopt?dir:stage,patches),new UTF8Encoding(false));
            if(!adopt) {
                if(present) {
                    if(hasData ? !Owns(dir,prior,patches) : Directory.EnumerateFileSystemEntries(dir).Any())
                        throw new IOException(Conflict);
                    Directory.Move(dir,backup);oldMoved=true;
                }
                Directory.Move(stage,dir);activated=true;
            }
            if(File.Exists(note))File.Replace(newNote,note,backup+".txt");
            else File.Move(newNote,note);
        } catch {
            if(activated)Directory.Move(dir,stage);
            if(oldMoved)Directory.Move(backup,dir);
            throw;
        }
        status(99,"Infinite Inferno  ·  "+Kit.labels[game]+" ready");
    }
}
