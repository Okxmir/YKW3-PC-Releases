// Integration of the installer, with real files and a separate destination from the player.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using YW3PC;

static class ControleDepot {
    sealed class Couper : IProgress<Avancement> {
        public readonly CancellationTokenSource Source=new CancellationTokenSource();
        public void Report(Avancement a){
            if(a.PourMille>7 && a.PourMille<450)Source.Cancel();
        }
    }
    static void Refuser(bool echec,string mot){if(echec)throw new IOException(mot);}
    static void VerifierDossiers(string baseHD,HashSet<string> admis){
        var noms=Directory.EnumerateDirectories(Path.Combine(baseHD,"Langues")).Select(p=>Path.GetFileName(p));
        Refuser(!admis.SetEquals(noms),"Une autre langue a été reçue.");
    }
    static IEnumerable<string> Empreinte(string dir){
        return Directory.GetFiles(dir).OrderBy(n=>n).Select(n=>new FileInfo(n)).Select(info=>info.Name+" "+info.Length+" "+info.LastWriteTimeUtc.Ticks);
    }
    static int Main(string[] args){
        try{
            Process.GetCurrentProcess().PriorityClass=ProcessPriorityClass.BelowNormal;
            var racine=AppDomain.CurrentDomain.BaseDirectory;
            string hd=Path.Combine(racine,"HD");
            string journal=Path.Combine(racine,"preuve.tsv");
            Refuser(args.Length!=2||Directory.Exists(hd)||File.Exists(journal)||
                    !File.Exists(Path.Combine(racine,"essai.local")),"Nouveau dossier isolé requis");
            Directory.CreateDirectory(Path.Combine(hd,"Commun"));
            var p=new Profil(racine,Path.Combine(racine,"isole"));
            p.Explorer(args[0]);
            Refuser(p.Sources.Any(s=>!Profil.Compatible(s)),"Cartouches absentes");
            Depot.Definir(p,args[1]);
            var actif=new HashSet<string>();
            var init=new Dictionary<string,string[]>();
            using(var log=new StreamWriter(journal,false)){
                log.WriteLine("langue\tfichiers\tpartiel\treprise\tcontrole_initial\tconserves");
                foreach(int i in new[]{0,1,2,3,4}){
                    p.Choisir(i);
                    var lg=p.Code;
                    var rep=p.DossierLangue(lg);
                    Refuser(Depot.Pret(p,i)||Directory.Exists(rep),"Pack déjà présent");
                    bool bloque=false;
                    try{Depot.Installer(p,(i+1)%5,CancellationToken.None,null);}
                    catch(InvalidOperationException){bloque=true;}
                    Refuser(!bloque,"Édition différente acceptée");
                    long part=0;long stamp=0;
                    if(i==0){
                        var pro=new Couper();
                        try{Depot.Installer(p,i,pro.Source.Token,pro);}
                        catch(OperationCanceledException){}
                        var tmp=Directory.GetFiles(rep,"*.part").Single();
                        part=new FileInfo(tmp).Length;
                        stamp=File.GetCreationTimeUtc(tmp).Ticks;
                        Refuser(!pro.Source.IsCancellationRequested || part<1048576||part>=new FileInfo(Path.Combine(args[1],lg,"Traduction.yhd")).Length
                                ||Depot.Pret(p,i)||File.Exists(Path.Combine(rep,"installe.txt")),"Interruption incomplète");
                    }
                    Depot.Installer(p,i,CancellationToken.None,null);
                    Refuser(!Depot.Pret(p,i),"Pas de reçu");
                    if(i==0)Refuser(File.GetCreationTimeUtc(Path.Combine(rep,"Traduction.yhd")).Ticks!=stamp,"Reprise non effectuée");
                    actif.Add(lg);VerifierDossiers(hd,actif);
                    int n=Depot.Verifier(p,i,CancellationToken.None);
                    Refuser(n!=5 ||Directory.GetFiles(rep,"*.part").Length!=0,"Complément incomplet");
                    foreach(var kv in init)
                        Refuser(!kv.Value.SequenceEqual(Empreinte(p.DossierLangue(kv.Key))),"Contenu déjà installé modifié");
                    init[lg]=Empreinte(rep).ToArray();
                    log.WriteLine(lg+"\t"+n+"\t"+part+"\t"+(i==0?"oui":"sans objet")+"\tOK\t"+(actif.Count-1));
                    log.Flush();
                    Console.WriteLine(lg+" : "+n+" fichiers contrôlés, "+(actif.Count-1)+" packs conservés");
                }
                Depot.Definir(p,Path.Combine(racine,"isole"));
                for(int n=4;n>=0;--n){
                    p.Choisir(n);
                    Refuser(!Depot.Pret(p,n)||!init[p.Code].SequenceEqual(Empreinte(p.DossierLangue(p.Code))),"Dépendance à la source");
                }
                Console.WriteLine("Five editions ready offline.");
            }
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
