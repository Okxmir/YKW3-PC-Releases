using System.Security.Cryptography;
using System.Text;
using System.Diagnostics;
using System.Net;
using System.Text.RegularExpressions;

internal static class Updates {
    public static bool Installed {get;private set;}
    const string Releases="https://github.com/Okxmir/YKW3-PC-Releases/releases/";
    public const string Asset="YKW3-Linux-Builder-x86_64.AppImage";
    public static readonly Version Current=new(typeof(Updates).Assembly.GetName().Version.ToString(3));
    internal record Manifest(Version Version,long Bytes,string Digest);
    // Detached RSA signature on the exact bytes following the first LF.
    internal static Manifest Parse(byte[] data,RSA key){
        int i=Array.IndexOf(data,(byte)10);
        if(i<1 || data.Length>4096)throw new InvalidDataException("Invalid update index");
        var sig=Convert.FromBase64String(Encoding.ASCII.GetString(data,0,i));
        var body=data.AsSpan(i+1);
        if(!key.VerifyData(body,sig,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1))
            throw new InvalidDataException("Update signature rejected");
        var m=Regex.Match(Encoding.ASCII.GetString(body),@"\AYKW3-LINUX-X64-1 ([0-9]+\.[0-9]+\.[0-9]+) ([0-9]{1,10}) ([a-f0-9]{64})\n\z");
        if(!m.Success || !Version.TryParse(m.Groups[1].Value,out var v) || !long.TryParse(m.Groups[2].Value,out var size) || size is < 20 or > 1073741824)
            throw new InvalidDataException("Invalid Linux manifest");
        return new(v,size,m.Groups[3].Value);
    }
    internal static async Task Install(string path,Manifest m,Stream src,CancellationToken cancel){
        if(m.Version<=Current || new FileInfo(path).LinkTarget!=null)throw new InvalidDataException("Not a newer Linux build");
        var tmp=path+".download-"+Guid.NewGuid().ToString("N");
        try {
            await using(var dst=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                var buf=new byte[131072]; int read;
                while((read=await src.ReadAsync(buf,cancel))!=0){
                    if(dst.Length+read>m.Bytes)throw new InvalidDataException("Update too large");
                    await dst.WriteAsync(buf.AsMemory(0,read),cancel);
                }
                dst.Flush(true);
                if(dst.Length!=m.Bytes)throw new InvalidDataException("Incomplete update");
            }
            if(Kit.Hash(tmp)!=m.Digest || !Kit.IsElf(tmp))throw new InvalidDataException("Linux package verification failed");
            File.SetUnixFileMode(tmp,UnixFileMode.UserRead|UnixFileMode.UserWrite|UnixFileMode.UserExecute);
            File.Move(tmp,path,true);
        } finally {File.Delete(tmp);}
    }
    public static async Task<string> Check(Action<string> status){
        var path=Environment.GetEnvironmentVariable("APPIMAGE");
        if(string.IsNullOrEmpty(path)||!Path.IsPathFullyQualified(path)||!Kit.IsElf(path))return "Source build";
        using var http=new HttpClient{Timeout=TimeSpan.FromSeconds(10),MaxResponseContentBufferSize=4096};
        http.DefaultRequestHeaders.UserAgent.ParseAdd("YKW3-Linux/"+Current);
        using var index=await http.GetAsync(Releases+"latest/download/Linux-x86_64.txt");
        if(index.StatusCode==HttpStatusCode.NotFound)return "No Linux release yet";
        index.EnsureSuccessStatusCode();
        using var key=RSA.Create();
        key.FromXmlString(Trust.RSA);
        var m=Parse(await index.Content.ReadAsByteArrayAsync(),key);
        if(m.Version<=Current)return "Up to date";
        status("Updating to "+m.Version);
        using var timeout=new CancellationTokenSource(TimeSpan.FromMinutes(6));
        using var response=await http.GetAsync(Releases+"download/v"+m.Version+"/"+Asset,HttpCompletionOption.ResponseHeadersRead,timeout.Token);
        response.EnsureSuccessStatusCode();
        using var content=await response.Content.ReadAsStreamAsync(timeout.Token);
        await Install(path,m,content,timeout.Token);
        Installed=true;
        return "Updated to "+m.Version;
    }
}
