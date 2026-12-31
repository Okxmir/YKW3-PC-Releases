// Exercise with three sources containing only one interface sheet each.
// The cache belongs to the control and contains no player data.
using System;
using System.IO;
using System.Linq;
using System.Threading;
using YW3PC;

static class ControleReparation {
    static int Main(string[] args){
        try{
            var root=AppDomain.CurrentDomain.BaseDirectory;
            if(args.Length!=1 || !File.Exists(Path.Combine(root,"essai.local")) ||
               Directory.Exists(Path.Combine(root,"Donnees")) ||
               Path.Combine(root,"Donnees")!=Environment.GetEnvironmentVariable("YKW3_TEST_DATA"))
                throw new InvalidOperationException("Control profile.");
            var profil=new Profil(root,null);
            profil.Explorer(args[0]);
            profil.Choisir(1);
            if(!profil.Multilingue || profil.Code!="fr" || Depot.Pret(profil,1))
                throw new InvalidOperationException("Unexpected check cover.");
            var dossier=profil.DossierLangue("fr");
            var avant=File.ReadAllBytes(Path.Combine(dossier,"Enseignes.yhp"));
            foreach(string etape in new[]{"autre","illisible","conforme"}){
                Depot.Definir(profil,Path.Combine(root,etape));
                string erreur="";
                try{Depot.Installer(profil,1,CancellationToken.None,null);}
                catch(InvalidDataException ex){erreur=ex.Message;}
                catch(IOException ex){erreur=ex.Message;}
                if(etape=="autre" && !erreur.Contains("taille incorrecte") ||
                   etape=="illisible" && !erreur.Contains("SHA-256") ||
                   etape=="conforme" && erreur!="")
                    throw new IOException("Step "+etape+" inattendue. "+erreur);
                Console.WriteLine(etape+"   "+(erreur==""?"OK":erreur));
                if(etape!="conforme"){
                    if(Depot.Pret(profil,1)||File.Exists(Path.Combine(dossier,"installe.txt"))||
                       !avant.SequenceEqual(File.ReadAllBytes(Path.Combine(dossier,"Enseignes.yhp"))))
                        throw new IOException("A failure changed the cache or produced a receipt.");
                }
            }
            if(!Depot.Pret(profil,1)||Depot.Verifier(profil,1,CancellationToken.None)!=5 ||
               Directory.GetDirectories(Path.Combine(root,"HD","Langues")).Length!=1 ||
               Directory.GetFiles(dossier,"*.invalide").Length!=1 || Directory.GetFiles(dossier,"*.part").Length!=0)
                throw new IOException("Failure of repair control.");
            var secours=Directory.GetFiles(Path.Combine(profil.Donnees,"sauvegardes","HD-fr"),"*-Enseignes.yhp").Single();
            if(!avant.SequenceEqual(File.ReadAllBytes(secours)))throw new IOException("Different backup copy.");
            Console.WriteLine("Checked French cache and old file retained.");
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
