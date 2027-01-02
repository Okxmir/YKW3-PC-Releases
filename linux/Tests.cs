using System.Security.Cryptography;
using System.Text;
static class Tests {
    static void Check(bool ok){if(!ok)throw new Exception("Linux self-test failed");}
    static void Reject(Action call){try{call();}catch(InvalidDataException){return;}throw new Exception("Expected rejection");}
    public static int Run(){
        using var dir=new Scratch();
        using var key=RSA.Create(2048);
        var bytes=File.ReadAllBytes(Environment.ProcessPath);
        var dest=Path.Combine(dir.PathName,"test image");
        File.WriteAllText(dest,"current");
        var hash=Convert.ToHexStringLower(SHA256.HashData(bytes));
        var body=Encoding.ASCII.GetBytes($"YKW3-LINUX-X64-1 99.0.0 {bytes.Length} {hash}\n");
        var sig=key.SignData(body,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1);
        byte[] manifest=[..Encoding.ASCII.GetBytes(Convert.ToBase64String(sig)+"\n"),..body];
        var m=Updates.Parse(manifest,key);
        manifest[^2]^=1;
        Reject(()=>Updates.Parse(manifest,key));
        void Install(Updates.Manifest v,byte[] buffer)=>Updates.Install(dest,v,new MemoryStream(buffer),default).GetAwaiter().GetResult();
        Reject(()=>Install(m with{Version=Updates.Current},bytes));
        Reject(()=>Install(m,bytes[..^1]));
        Reject(()=>Install(m,[..bytes,0]));
        var bad=bytes.ToArray();bad[^1]^=1;
        Reject(()=>Install(m,bad));
        Check(File.ReadAllText(dest)=="current");
        Install(m,bytes);
        Check(Kit.Hash(dest)==hash && File.GetUnixFileMode(dest).HasFlag(UnixFileMode.UserExecute));
        using var trust=RSA.Create();trust.FromXmlString(Trust.RSA);Check(trust.KeySize>=2048);
        var sample=new Online(new string('a',20)+".supabase.co","sb_publishable_"+new string('x',32),Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)));
        Check(Online.Valid(sample));
        Check(!Online.Valid(sample with{Host=sample.Host+".example.org"}));
        Check(!Online.Valid(sample with{Key="sb_secret_"+new string('x',32)}));
        Check(!Online.Valid(sample with{Seed="wrong"}));
        if(Online.Profile!=null){
            Directory.CreateDirectory(Kit.store);
            var info=Kit.Command(Kit.store,"Engine");
            string channel;
            using(var match=Match.Create(info,0)){
                Check(match!=null);
                channel=info.Environment["YKW3_ONLINE_CHANNEL"];
                Check(File.Exists(channel) && new FileInfo(channel).Length==64);
                Check(File.GetUnixFileMode(channel)==(UnixFileMode.UserRead|UnixFileMode.UserWrite));
                Check(BitConverter.ToInt32(File.ReadAllBytes(channel),16)>0);
            }
            Check(!File.Exists(channel));
            Console.WriteLine("Online profile, shared port and private channel cleanup OK");
        }
        var invite=new Invitation("AAAAAAAAAAAAAAAAAAAAAA");
        Check(invite.Open(invite.Seal(bytes[..128])).SequenceEqual(bytes[..128]));
        Check(invite.Open("invalid")==null);
        var asm=typeof(Kit).Assembly;
        foreach(var id in Kit.ids.Append("common"))Check(asm.GetManifestResourceStream("Inferno."+id+".gz")!=null);
        Check(asm.GetManifestResourceStream("MenuTextureHints")!=null);
        foreach(var file in new[]{"Engine","tools/ctrx","tools/recomp","Builder/libykw3codec.so"})Check(Kit.IsElf(Path.Combine(Kit.root,file)));
        var command=Kit.Command(dir.PathName,Path.Combine(Kit.root,"Engine"),"--help");
        command.Environment["YKW3_DATA"]=dir.PathName;
        using(var engine=System.Diagnostics.Process.Start(command)){
            engine.WaitForExit();Check(engine.ExitCode==0);
        }
        Check(Directory.Exists(Path.Combine(dir.PathName,"Logs")));
        Check(PadArt.CheckCodec());
        var input=Path.Combine(dir.PathName,"empty.3ds");
        File.WriteAllText(input,"empty");
        try{Kit.Detect(input);throw new Exception("Invalid cartridge accepted");}catch(IOException){}
        Console.WriteLine("Linux assets, update authentication, rollback rejection, transport and cartridge checks OK");
        return 0;
    }
    sealed class Scratch : IDisposable {
        public readonly string PathName=Directory.CreateTempSubdirectory("ykw3-tests-").FullName;
        public void Dispose()=>Directory.Delete(PathName,true);
    }
}
