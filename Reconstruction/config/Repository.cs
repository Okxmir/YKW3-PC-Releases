using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using System.Globalization;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Threading;
using System.Reflection;
using System.Diagnostics;

namespace YW3PC {
public sealed class Avancement {
    public readonly int PourMille;
    public readonly string Texte;
    public Avancement(int n,string texte){PourMille=n;Texte=texte;}
}
public static class Depot {
    // All paths here are flat file names from a catalogue embedded at build time.
    // The local or HTTPS source can supply data, never code, paths or hashes.
    sealed class Objet {
        public string Nom,Somme;
        public long Octets;
    }
    static readonly Dictionary<string,List<Objet>> catalogue=Catalogue();
    static Dictionary<string,List<Objet>> Catalogue(){
        var liste=new Dictionary<string,List<Objet>>();
        foreach(var lg in Profil.Codes)liste.Add(lg,new List<Objet>());
        using(var flux=Assembly.GetExecutingAssembly().GetManifestResourceStream("Packs.txt")){
            if(flux==null)return liste;
            using(var lecteur=new StreamReader(flux,Encoding.UTF8)){
                while(!lecteur.EndOfStream){
                    string s=lecteur.ReadLine();
                    if(String.IsNullOrEmpty(s)||s.StartsWith("#"))continue;
                    var a=s.Split('\t');
                    if(a.Length!=4||!liste.ContainsKey(a[0])||!Regex.IsMatch(a[3],@"\A[0-9a-f]{64}\z"))
                        throw new InvalidDataException("Catalogue HD incorrect.");
                    var nom=a[1];
                    if(nom!="Traduction.yhd"&&nom!="Enseignes.yhp"&&
                       !Regex.IsMatch(nom,@"\Ayw3_evop_0103_"+a[0]+@"\.(yhv|yht|yvc)\z"))
                        throw new InvalidDataException("Unknown HD file.");
                    long taille=Int64.Parse(a[2],CultureInfo.InvariantCulture);
                    if(taille<16||taille>5L*1024*1024*1024||liste[a[0]].Any(o=>o.Nom==nom))
                        throw new InvalidDataException("HD file announced twice or beyond limits.");
                    liste[a[0]].Add(new Objet{Nom=nom,Octets=taille,Somme=a[3]});
                }
            }
        }
        foreach(var paire in liste){
            if(paire.Value.Count>0 && paire.Value.Count!=5)throw new InvalidDataException("Pack incomplet "+paire.Key);
        }
        return liste;
    }
    static string SourceFichier(Profil p){return Path.Combine(p.Donnees,"source-packs.txt");}
    public static string Reglage(Profil p){
        var f=SourceFichier(p);
        if(!File.Exists(f))return "";
        if(new FileInfo(f).Length>4096)throw new InvalidDataException("Address of the packs too long.");
        return File.ReadAllText(f,Encoding.UTF8).Trim();
    }
    static Uri EnLigne(string s){
        Uri u;
        if(!Uri.TryCreate(s,UriKind.Absolute,out u)||u.Scheme!=Uri.UriSchemeHttps||
            !String.IsNullOrEmpty(u.UserInfo)||u.Fragment!=""||u.Query!="")return null;
        return new Uri(u.AbsoluteUri.TrimEnd('/')+"/");
    }
    public static void Definir(Profil p,string s) {
        if(s.Length>2048||s.IndexOfAny(new[]{'\0','\r','\n'})!=-1)
            throw new InvalidDataException("Emplacement non valide.");
        if(s!=""&&EnLigne(s)==null){
            if(!Local(s)||!Directory.Exists(s))throw new IOException("Indicates an existing local folder or private HTTPS address.");
            s=Path.GetFullPath(s);
        }
        Directory.CreateDirectory(p.Donnees);
        string file=SourceFichier(p);
        string key=Guid.NewGuid().ToString("N");
        string tmp=file+"."+key+".new";
        File.WriteAllText(tmp,s,new UTF8Encoding(false));
        if(File.Exists(file)){
            Directory.CreateDirectory(Path.Combine(p.Donnees,"sauvegardes"));
            File.Replace(tmp,file,Path.Combine(p.Donnees,"sauvegardes","source-"+key+".txt"));
        }else File.Move(tmp,file);
    }
    static bool Local(string s){return Regex.IsMatch(s,@"\A[a-zA-Z]:[\\/]");}
    static string Source(Profil p){
        var s=Reglage(p);
        if(s!="")return s;
        var parent=Path.GetDirectoryName(p.Racine);
        var dossiers=new List<string>();
        dossiers.Add(Path.Combine(p.Racine,"Packs"));
        if(!String.IsNullOrEmpty(parent)){
            dossiers.Add(Path.Combine(parent,"Packs"));
            var grand=Path.GetDirectoryName(parent);
            if(!String.IsNullOrEmpty(grand))dossiers.Add(Path.Combine(grand,"Packs"));
        }
        dossiers.Add(@"D:\YoKaiWatch3-1080p\Packs");
        return dossiers.FirstOrDefault(x=>File.Exists(Path.Combine(x,"Catalogue-HD.txt")))??"";
    }
    public static string Description(Profil p){
        string s=Source(p);
        return s==""?"Aucun dossier Packs détecté.":"Source actuelle   "+s;
    }
    public static string Taille(int n){
        long v=catalogue[Profil.Codes[n]].Sum(x=>x.Octets);
        return v==0?"À préparer":Gio(v)+" Gio";
    }
    static string Gio(long n){
        return (n/1073741824.0).ToString("0.00",CultureInfo.GetCultureInfo("fr-FR"));
    }
    static bool Presente(string f,Objet o){
        var info=new FileInfo(f);
        return info.Exists && (info.Attributes&FileAttributes.ReparsePoint)==0 && info.Length==o.Octets;
    }
    static string Recu(string rep,List<Objet> liste){
        var s=new StringBuilder();
        foreach(var o in liste){
            var f=Path.Combine(rep,o.Nom);
            if(!Presente(f,o))return null;
            s.Append(o.Somme).Append(' ').Append(File.GetLastWriteTimeUtc(f).Ticks.ToString(CultureInfo.InvariantCulture)).Append(' ').Append(o.Nom).Append('\n');
        }
        return s.ToString();
    }
    public static bool Pret(Profil p,int n){
        if(n<0||n>=5)return false;
        if(!p.Multilingue)return n==0 && p.Packs==14 && p.Films==8 && p.Lettrages>0;
        var code=Profil.Codes[n];var rep=p.DossierLangue(code);
        var liste=catalogue[code];
        if(liste.Count==0)return false;
        try{
            var f=Path.Combine(rep,"installe.txt");
            if(!File.Exists(f)||new FileInfo(f).Length>4096)return false;
            var expected=Recu(rep,liste);
            return expected!=null && File.ReadAllText(f,Encoding.UTF8)==expected;
        }catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
    }
    static bool Conforme(string f,Objet o,CancellationToken cancel) {
        if(!Presente(f,o))return false;
        using(var h=SHA256.Create())
        using(var flux=new FileStream(f,FileMode.Open,FileAccess.Read,FileShare.Read,1048576,FileOptions.SequentialScan)){
            var buf=new byte[1048576];
            int n;
            while((n=flux.Read(buf,0,buf.Length))>0){
                cancel.ThrowIfCancellationRequested();
                h.TransformBlock(buf,0,n,null,0);
            }
            h.TransformFinalBlock(buf,0,0);
            return BitConverter.ToString(h.Hash).Replace("-","").ToLowerInvariant()==o.Somme;
        }
    }
    static void Dossier(string path){
        if(!Directory.Exists(path))Directory.CreateDirectory(path);
        if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("HD folder redirected.");
    }
    static void Publier(string tmp,string f,Profil p,string code){
        if(!File.Exists(f)){File.Move(tmp,f);return;}
        if((File.GetAttributes(f)&FileAttributes.ReparsePoint)!=0)throw new IOException("HD file redirected.");
        string bak=Path.Combine(p.Donnees,"sauvegardes","HD-"+code);
        Directory.CreateDirectory(bak);
        File.Replace(tmp,f,Path.Combine(bak,Guid.NewGuid().ToString("N")+"-"+Path.GetFileName(f)));
    }
    static void Copier(Stream input,Stream output,long reste,CancellationToken cancel,Action<long> maj) {
        var buf=new byte[1048576];
        long lus=0;
        while(lus<reste){
            cancel.ThrowIfCancellationRequested();
            var lu=input.Read(buf,0,(int)Math.Min(buf.Length,reste-lus));
            if(lu==0)throw new EndOfStreamException("Incomplete transfer. Relaunch the game to resume.");
            output.Write(buf,0,lu);lus+=lu;
            maj(lus);
        }
        if(input.ReadByte()!=-1)throw new InvalidDataException("The received file exceeds the announced size.");
    }
    static void Recevoir(string source,string code,Objet o,string tmp,CancellationToken cancel,Action<long> maj) {
        if(File.Exists(tmp)&&((File.GetAttributes(tmp)&FileAttributes.ReparsePoint)!=0))
            throw new IOException("Temporary file redirected.");
        using(var dest=new FileStream(tmp,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None,1048576,FileOptions.SequentialScan)){
            long depart=dest.Length;
            if(depart>o.Octets || depart==o.Octets)throw new InvalidDataException("Provisional part to be checked.");
            dest.Position=depart;
            var url=EnLigne(source);
            if(url==null){
                if(!Local(source))throw new IOException("Place the Packs folder near the game or indicate its source.");
                var src=Path.Combine(source,code,o.Nom);
                if(!Presente(src,o))throw new IOException("File missing or incorrect size in the package folder "+code+"   "+o.Nom);
                using(var f=new FileStream(src,FileMode.Open,FileAccess.Read,FileShare.Read,1048576,FileOptions.SequentialScan)){
                    f.Position=depart;Copier(f,dest,o.Octets-depart,cancel,n=>maj(depart+n));
                }
            }else{
                var req=(HttpWebRequest)WebRequest.Create(new Uri(url,code+"/"+o.Nom));
                req.AllowAutoRedirect=false;req.Timeout=30000;req.ReadWriteTimeout=30000;
                req.UserAgent="YKW3PC/1.0";req.UseDefaultCredentials=false;
                if(depart>0)req.AddRange(depart);
                using(cancel.Register(req.Abort)){
                    try{
                        using(var response=(HttpWebResponse)req.GetResponse()){
                            if(response.StatusCode==HttpStatusCode.OK && depart!=0){dest.Position=0;depart=0;}
                            else if(response.StatusCode!=HttpStatusCode.OK &&
                                !(response.StatusCode==HttpStatusCode.PartialContent&&
                                  (response.Headers["Content-Range"]??"").StartsWith("bytes "+depart+"-",StringComparison.Ordinal)))
                                throw new IOException("The pack server did not send the expected file.");
                            if(response.ContentLength>=0&&response.ContentLength!=o.Octets-depart)
                                throw new IOException("Incorrect download size.");
                            using(var flux=response.GetResponseStream())Copier(flux,dest,o.Octets-depart,cancel,n=>maj(depart+n));
                        }
                    }catch(WebException){cancel.ThrowIfCancellationRequested();throw;}
                }
            }
            dest.Flush(true);
        }
    }
    public static int Verifier(Profil p,int n,CancellationToken cancel){
        if(n<0||!p.Multilingue)return 0;
        string lg=Profil.Codes[n],d=p.DossierLangue(lg);
        var liste=catalogue[lg];
        if(liste.Count!=5)throw new InvalidDataException("Catalogue incomplet.");
        foreach(var o in liste){
            if(!Conforme(Path.Combine(d,o.Nom),o,cancel))
                throw new InvalidDataException("Pack "+lg+" absent ou modifié   "+o.Nom);
        }
        return liste.Count;
    }
    public static void Installer(Profil p,int n,CancellationToken cancel,IProgress<Avancement> rap){
        if(!p.Multilingue||n<0||n>=5||p.Selection!=n||Profil.Edition(p.Cartouche)!=n)
            throw new InvalidOperationException("Check the edition of the cartridge and the common pack.");
        var code=Profil.Codes[n];var liste=catalogue[code];
        if(liste.Count!=5)throw new IOException("The catalogue of this pack must be updated.");
        var rep=p.DossierLangue(code);
        Dossier(Path.Combine(p.Racine,"HD"));
        Dossier(Path.Combine(p.Racine,"HD","Langues"));Dossier(rep);
        string src=Source(p);
        long total=liste.Sum(o=>o.Octets),ok=0;
        var temps=Stopwatch.StartNew();
        using(var reservation=new FileStream(Path.Combine(rep,"controle.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None)){
            foreach(var o in liste){
                cancel.ThrowIfCancellationRequested();
                var f=Path.Combine(rep,o.Nom);
                var tmp=Path.Combine(rep,o.Somme+".part");
                if(rap!=null)rap.Report(new Avancement((int)(1000*ok/total),"Contrôle   ·   "+o.Nom));
                if(!Conforme(f,o,cancel)){
                    if(File.Exists(tmp)&&new FileInfo(tmp).Length>=o.Octets&&!Conforme(tmp,o,cancel))
                        File.Move(tmp,tmp+"."+Guid.NewGuid().ToString("N")+".invalide");
                    long initial=File.Exists(tmp)?new FileInfo(tmp).Length:0;
                    if(initial<o.Octets){
                        if(src=="")throw new IOException("Folder Packs not found. Choose its source to install the pack "+code+".");
                        if(new DriveInfo(Path.GetPathRoot(rep)).AvailableFreeSpace<o.Octets-initial+1048576)
                            throw new IOException("Insufficient disk space for "+o.Nom+".");
                        Recevoir(src,code,o,tmp,cancel,delegate(long lu){
                            if(rap!=null&&(temps.ElapsedMilliseconds>=130||lu==o.Octets)){
                                var cumul=ok+lu;temps.Restart();
                                rap.Report(new Avancement((int)(1000*cumul/total),
                                    Gio(cumul)+" / "+Gio(total)+" Gio   ·   "+o.Nom));
                            }
                        });
                        if(rap!=null)rap.Report(new Avancement((int)(1000*(ok+o.Octets)/total),"Contrôle d’intégrité   ·   "+o.Nom));
                        if(!Conforme(tmp,o,cancel)){
                            File.Move(tmp,tmp+"."+Guid.NewGuid().ToString("N")+".invalide");
                            throw new InvalidDataException("The SHA-256 control failed to "+o.Nom+". Le fichier est écarté.");
                        }
                    }
                    cancel.ThrowIfCancellationRequested();
                    Publier(tmp,f,p,code);
                }
                ok+=o.Octets;
            }
            cancel.ThrowIfCancellationRequested();
            var recu=Recu(rep,liste);
            if(recu==null)throw new InvalidDataException("Incomplete package at the end of installation.");
            string preuve=Path.Combine(rep,Guid.NewGuid().ToString("N")+".new");
            File.WriteAllText(preuve,recu,new UTF8Encoding(false));
            Publier(preuve,Path.Combine(rep,"installe.txt"),p,code);
        }
        if(rap!=null)rap.Report(new Avancement(1000,"Installation vérifiée"));
    }
}
}
