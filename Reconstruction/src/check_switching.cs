// Persistence exercise on an isolated control profile.
// contains no data and each pack must already be fully present.
using System;
using System.IO;
using System.Linq;
using System.Threading;
using YW3PC;

static class ControleBascule {
    static int Main(string[] args) {
        try {
            var root=AppDomain.CurrentDomain.BaseDirectory;
            string dest=Path.Combine(root,"Donnees"), vide=Path.Combine(root,"HorsLigne");
            if(args.Length!=2 || dest!=Environment.GetEnvironmentVariable("YKW3_TEST_DATA") ||
               !File.Exists(Path.Combine(root,"essai.local")) || !Directory.Exists(vide) ||
               Directory.EnumerateFileSystemEntries(vide).Any())
                throw new InvalidOperationException("Control profile.");
            var profil=new Profil(root,null);
            profil.Explorer(args[0]);
            if(!profil.Multilingue || Enumerable.Range(0,5).Any(n=>Profil.Edition(profil.Sources[n])!=n))
                throw new InvalidOperationException("Five editions expected.");
            if(args[1]=="preparer"){
                if(Directory.Exists(dest))throw new IOException("A profile already exists.");
                Depot.Definir(profil,vide);
                foreach(int n in Enumerable.Range(0,5)){
                    profil.Choisir(n);
                    // Check by normal path. A missing byte would require
                    // a real source and must make this exercise fail.
                    Depot.Installer(profil,n,CancellationToken.None,null);
                    if(!Depot.Pret(profil,n))throw new IOException(profil.Code);
                    Console.WriteLine(profil.Code+" vérifié dans le cache");
                }
            }else{
                int i=Array.IndexOf(Profil.Codes,args[1]);
                if(i<0 || Depot.Reglage(profil)!=vide ||
                   Enumerable.Range(0,5).Any(n=>!Depot.Pret(profil,n)))
                    throw new IOException("Cache non disponible hors connexion.");
                profil.Choisir(i);
                profil.Ecrire();
                var relu=new Profil(root,null);
                if(relu.Selection!=i || relu.Code!=args[1] || relu.Cartouche!=profil.Sources[i] ||
                   relu.Nombre("language",-1)!=i+1 || relu.Oui("show_launcher",true) ||
                   relu.Packs!=15 || relu.Films!=8 || relu.Variantes!=5 || relu.Lettrages==0 ||
                   Enumerable.Range(0,5).Any(n=>relu.Sources[n]!=profil.Sources[n]))
                    throw new IOException("The rereaded edition does not match the recorded choice.");
                Console.WriteLine("Edit reread "+relu.Code);
            }
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
