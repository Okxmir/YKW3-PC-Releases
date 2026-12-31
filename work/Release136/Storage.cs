using System;
using System.IO;
using System.Collections.Generic;
using System.Web.Script.Serialization;

namespace YW3PC {
internal sealed class PackSpace {
    // The same catalog and selection rules as Builder/entry.py. Keep filenames
    // inside the executable, independent of user-editable installation files.
    static readonly Dictionary<string,object[]> Catalog=ReadCatalog();
    static Dictionary<string,object[]> ReadCatalog(){
        using(var reader=new StreamReader(typeof(PackSpace).Assembly.GetManifestResourceStream("PC.Storage")))
            return new JavaScriptSerializer().Deserialize<Dictionary<string,object[]>>(reader.ReadToEnd());
    }

    internal string Summary, Details, Hint;
    internal long Installed, MissingReference;
    static string GB(double bytes){return (bytes/1e9).ToString("N1")+" GB";}
    internal PackSpace(int language,int mode){
        if(mode==2){
            Summary="Original graphics";
            Details="No HD pack required. Existing HD files stay on disk.";
            Hint="Uses the original cartridge. Allow extra space for game files and tools.";
            return;
        }
        bool selected=language>=0 && language<Kit.ids.Length;
        var prefix="Languages/"+(selected?Kit.ids[language]:"fr")+"/";
        long[] reference=new long[2],installed=new long[2],missing=new long[2];
        foreach(var row in Catalog){
            string key=row.Key;
            if(!key.StartsWith("Common/",StringComparison.Ordinal) && !key.StartsWith(prefix,StringComparison.Ordinal))continue;
            int group=key.EndsWith(".yhd",StringComparison.Ordinal)||key.EndsWith(".yhp",StringComparison.Ordinal)?0:1;
            if(mode==1 && group==1)continue;
            long bytes=Convert.ToInt64(row.Value[0]);
            reference[group]+=bytes;
            long size=0;
            if(selected){
                try{
                    var file=new FileInfo(Path.Combine(Kit.root,"Assets",key));
                    if(file.Exists && file.Length>=16)size=file.Length;
                }catch(IOException){}catch(UnauthorizedAccessException){}catch(System.Security.SecurityException){}
            }
            if(size>0)installed[group]+=size;
            else missing[group]+=bytes;
        }
        Installed=installed[0]+installed[1];
        MissingReference=missing[0]+missing[1];
        // Compression varies with content. Apply the previous build estimates
        // only to the fraction that is still absent. Never discount local data.
        double textures=installed[0]+14.407e9*missing[0]/reference[0];
        double movies=mode==0?installed[1]+24.25e9*missing[1]/reference[1]:0;
        bool complete=MissingReference==0;
        Summary=(complete?"HD pack on disk   ":"Estimated HD pack   ")+GB(textures+movies);
        Details="Textures "+(missing[0]>0?"≈ ":"")+GB(textures);
        if(mode==0)Details+="    ·    Movies "+(missing[1]>0?"≈ ":"")+GB(movies);
        if(!complete)Details+="    ·    "+(Installed>0?GB(Installed)+" on disk":"Extra setup space required");
        Hint=complete?"Measured for this edition. Only the selected HD files are counted.":
            "Estimated after local processing. Sizes vary with compression."+
            "\nHD free-space check"+(selected?"":" (typical edition)")+": "+
            GB(MissingReference+6L*1024*1024*1024)+" for missing reference files and workspace."+
            "\nAllow additional space for tools and temporary files.";
        Hint+="\nExcludes the cartridge, game files and tools. These sizes are not downloads.";
    }
}
}

