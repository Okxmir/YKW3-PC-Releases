// Isolated from real configurator without display on screen or access to game profile.
using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Collections.Generic;
using YW3PC;

static class ControleAccueil {
    static IEnumerable<T> Elements<T>(DependencyObject v) where T:DependencyObject {
        T t=v as T;
        if(t!=null)yield return t;
        foreach(object c in LogicalTreeHelper.GetChildren(v)){
            var elem=c as DependencyObject;
            if(elem==null)continue;
            foreach(T sub in Elements<T>(elem))yield return sub;
        }
    }
    static void Capturer(Fenetre fen,Profil p,string fichier) {
        var vis=((Viewbox)fen.Content).Child;
        vis.Measure(new Size(1040,620));
        vis.Arrange(new Rect(0,0,1040,620));
        vis.UpdateLayout();
        var bmp=new RenderTargetBitmap(1040,620,96,96,PixelFormats.Pbgra32);
        bmp.Render(vis);
        var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(bmp));
        using(var f=new FileStream(fichier,FileMode.CreateNew))enc.Save(f);
        var buttons=Elements<Button>(vis).ToList();
        string[] labels=Elements<TextBlock>(vis).Select(t=>t.Text).ToArray();
        int i=p.Selection;
        if(i>=0) {
            if(!labels.Contains("Installer et jouer") || !labels.Any(l=>l.Contains("seul le pack "+Profil.Libelles[i]+" ")) ||
               !buttons.Any(b=>(b.ToolTip as string)=="Installer uniquement le pack "+p.Langue+" puis jouer"))
                throw new InvalidDataException("The presentation does not match the pack "+p.Code);
            if(!buttons.Any(b=>AutomationProperties.GetName(b)==Profil.Langues[i] &&
                         AutomationProperties.GetItemStatus(b).StartsWith("Sélectionné, ")))
                throw new InvalidDataException("Choice not indicated "+p.Code);
        } else if(!labels.Contains("Ajoute le fichier de ton jeu pour commencer.")) {
            throw new InvalidDataException("No copies indicated.");
        }
        Console.WriteLine(Path.GetFileName(fichier)+"   "+labels.Count(c=>c=="Ajouter…")+" édition(s) à ajouter");
    }
    [STAThread] static int Main(string[] args) {
        try {
            string d=AppDomain.CurrentDomain.BaseDirectory;
            if(args.Length!=1||!File.Exists(Path.Combine(d,"essai.local"))||Directory.Exists(Path.Combine(d,"HD")))
                throw new IOException("Independent test required.");
            var app=new Application();
            app.ShutdownMode=ShutdownMode.OnExplicitShutdown;
            Directory.CreateDirectory(Path.Combine(d,"HD","Commun"));
            var p=new Profil(d,Path.Combine(d,"profil"));
            if(p.Selection!=-1)throw new IOException("A cartridge shall be placed in the test file.");
            var vide=new Fenetre(p);
            Capturer(vide,p,Path.Combine(d,"debut.png"));
            vide.Close();
            p.Explorer(args[0]);
            if(p.Sources.Any(s=>!Profil.Compatible(s)))throw new IOException("Missing edition.");
            var unique=new Profil(d,Path.Combine(d,"seule"));
            unique.Cartouche=p.Sources[1];
            if(unique.Sources.Count(s=>Profil.Compatible(s))!=1)throw new IOException("Profile not isolated.");
            var fr=new Fenetre(unique);
            Capturer(fr,unique,Path.Combine(d,"fr-seul.png"));
            fr.Close();
            p.Choisir(1);
            var fen=new Fenetre(p);
            foreach(int i in new[]{1,4,0,3,2,1}){
                var btn=Elements<Button>(fen).Single(b=>AutomationProperties.GetName(b)==Profil.Langues[i]);
                btn.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
                if(p.Selection!=i||Profil.Edition(p.Cartouche)!=i||Depot.Pret(p,i))
                    throw new InvalidDataException("Incorrect cartridge or pack condition.");
                if(!File.Exists(Path.Combine(d,p.Code+".png")))Capturer(fen,p,Path.Combine(d,p.Code+".png"));
            }
            fen.Close();
            if(Directory.Exists(Path.Combine(d,"HD","Langues")))throw new Exception("The choice has launched a transfer without validation");
            Console.WriteLine("Five selections, no transfer before validation.");
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
