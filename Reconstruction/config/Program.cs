using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Text;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Effects;
using System.Windows.Shapes;
using Microsoft.Win32;
using Chemin = System.IO.Path;

namespace YW3PC {
public sealed partial class Fenetre : Window {

    public static int Inspecter(Profil p,string dossier){
        if(!p.Test || !Directory.Exists(dossier))throw new InvalidOperationException("Check profile missing.");
        var fen=new Fenetre(p);
        var bilan=new List<string>();
        var pages=new[]{"affichage","commandes","son","fichiers","xbox","playstation","langues"};
        for(int i=0;i<pages.Length;i++){
            int n=i==6?4:i<=3?i:1;
            fen.dispositif=i<=3||i==6?0:i-3;
            fen.MiseAJour(false);fen.Montrer(n);
            var vis=fen.racine;
            vis.Measure(new Size(Largeur,Hauteur));
            vis.Arrange(new Rect(0,0,Largeur,Hauteur));
            vis.UpdateLayout();
            var bmp=new RenderTargetBitmap(Largeur,Hauteur,96,96,PixelFormats.Pbgra32);
            bmp.Render(vis);
            var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bmp));
            using(var f=new FileStream(Chemin.Combine(dossier,pages[i]+".png"),FileMode.CreateNew))enc.Save(f);
            bilan.Add(pages[i]+" "+fen.pages[n].DesiredSize);
        }
        int initial=p.Selection;
        int tested=0;
        for(int i=0;i<5;i++){
            if(Profil.Edition(p.Sources[i])!=i)continue;
            fen.editions[i].RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            if(p.Selection!=i || Profil.Edition(p.Cartouche)!=i)
                throw new InvalidDataException("Incorrect editing after selection.");
            fen.Enregistrer(false);
            var relu=new Profil(p.Racine,p.Donnees);
            if(relu.Selection!=i || relu.Nombre("language",-1)!=i+1 || relu.Cartouche!=p.Cartouche ||
               relu.Lire("dump."+Profil.NumeroEdition(i),"")!=p.Cartouche)
                throw new InvalidDataException("La langue choisie n'a pas été conservée.");
            bilan.Add("Select "+p.Code+" "+Profil.Produits[i]+" "+Profil.NumeroEdition(i)+" "+(Depot.Pret(p,i)?"prête":Depot.Taille(i)));
            tested++;
        }
        if(initial>=0)p.Choisir(initial);
        fen.MiseAJour(false);
        bilan.Add("Edits saved and then rereaded "+tested);
        // Exercise the common save path using a separate test profile.
        p.Set("volume",37);p.Set("window_height",2160);p.Set("single_screen",true);p.Set("hd_focus",false);p.Set("smooth_edges",false);
        fen.Enregistrer(false);
        var second=new Profil(p.Racine,p.Donnees);
        if(second.Nombre("resolution",-1)!=5||second.Nombre("window_height",-1)!=1080||second.Nombre("volume",-1)!=37||!second.Oui("single_screen",false)||second.Oui("hd_focus",true)||second.Oui("smooth_edges",true))
            throw new InvalidDataException("First test failed.");
        p.Set("window_height",0);p.Set("resolution",8);p.Set("fullscreen",false);p.Set("hd_focus",true);p.Set("smooth_edges",true);fen.Enregistrer(false);
        var troisieme=new Profil(p.Racine,p.Donnees);
        if(troisieme.Nombre("resolution",-1)!=5 || troisieme.Nombre("window_height",-1)!=1080 ||
           troisieme.Oui("fullscreen",true) || !troisieme.Oui("hd_focus",false) || !troisieme.Oui("smooth_edges",false) || Directory.GetFiles(Chemin.Combine(p.Donnees,"sauvegardes"),"*.ini").Length<1)
            throw new InvalidDataException("Failed on the second test.");
        bilan.Add("1920 × 1080 in full screen and window, including after migration of settings.");
        bilan.Add("Source "+Profil.Compatible(p.Cartouche)+"  "+p.Packs+" packs  "+p.Films+" films");
        EssaiVerification(dossier,bilan);
        bilan.Add("Video supplements "+p.Variantes);
        bilan.Add("Lettrages "+p.Lettrages);
        if(Profil.LireLettrage(Chemin.Combine(p.Racine,"HD",p.Multilingue?"Commun":"","interface.yhd"))!=0)
            throw new InvalidDataException("The lettering control accepted a different format.");
        if(File.Exists(Chemin.Combine(p.Racine,Verification.Liste))){
            int n=Verification.Lire(p.Racine,System.Threading.CancellationToken.None,null);
            if(p.Multilingue&&Depot.Pret(p,p.Selection))
                n+=Depot.Verifier(p,p.Selection,System.Threading.CancellationToken.None);
            bilan.Add("Full installation, compliant files "+n);
        }
        File.WriteAllLines(Chemin.Combine(dossier,"controle.txt"),bilan,Encoding.UTF8);
        fen.Close();
        return 0;
    }
    [STAThread] public static int Main(string[] args){
        bool test=args.Length==3 && args[0]=="--controle";
        try{
            var app=new Application();
            if(test){
                string dossier=Chemin.GetFullPath(args[1]);
                if(Directory.Exists(dossier))throw new IOException("The file already exists.");
                Directory.CreateDirectory(dossier);
                return Inspecter(new Profil(args[2],Chemin.Combine(dossier,"isolé")),dossier);
            }
            var p=new Profil(AppDomain.CurrentDomain.BaseDirectory,null);
            return app.Run(new Fenetre(p));
        }catch(Exception e){
            if(test){
                var fichier=Chemin.Combine(args[1],"erreur-"+Guid.NewGuid().ToString("N")+".txt");
                if(Directory.Exists(args[1]))File.WriteAllText(fichier,e.ToString(),Encoding.UTF8);
            }else MessageBox.Show(e.Message,"Yo-kai Watch 3",MessageBoxButton.OK,MessageBoxImage.Error);
            return 1;
        }
    }
}
}
