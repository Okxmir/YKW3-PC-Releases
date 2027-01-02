using System.Text.Json;
using System.Text.RegularExpressions;

// Public client parameters only. Use the same group as the Windows release.
// The profile lives beside the real AppImage, outside its temporary mount.
internal sealed record Online(string Host, string Key, string Seed) {
    internal static readonly Online Profile;
    internal static readonly string ProfileStatus;
    internal static bool Valid(Online p) {
        if(p?.Host == null || p.Key == null || p.Seed == null) return false;
        if(!Regex.IsMatch(p.Host,@"\A[a-z0-9]{20}\.supabase\.co\z") ||
           !Regex.IsMatch(p.Key,@"\Asb_publishable_[A-Za-z0-9_-]{20,128}\z") ||
           p.Seed.Length != 44) return false;
        Span<byte> data=stackalloc byte[32];
        return Convert.TryFromBase64String(p.Seed,data,out int size) && size==32
            && Convert.ToBase64String(data)==p.Seed;
    }
    static Online() {
        ProfileStatus="Not configured";
        var image=Environment.GetEnvironmentVariable("APPIMAGE");
        string dir=!string.IsNullOrEmpty(image)&&Path.IsPathFullyQualified(image)
            ? Path.GetDirectoryName(image) : AppContext.BaseDirectory;
        string path=Path.Combine(dir,"YKW3-Online.json");
        var p=new Online(Project.Host,Project.Key,PublicGroup.Seed);
        if(File.Exists(path)) {
            ProfileStatus="Invalid profile";
            try {
                using var f=File.OpenRead(path);
                if(f.Length>2048)return;
                p=JsonSerializer.Deserialize<Online>(f);
            } catch(Exception e) when(e is IOException or UnauthorizedAccessException or JsonException) {return;}
        }
        if(!Valid(p))return;
        Profile=p;
        ProfileStatus="Configured";
    }
}
