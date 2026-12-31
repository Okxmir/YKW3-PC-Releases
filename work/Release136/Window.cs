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

    const int Largeur=1040,Hauteur=620,Gauche=412;
    readonly Profil profil;
    readonly Grid zone = new Grid();
    readonly Button[] onglets=new Button[5];
    readonly StackPanel[] pages=new StackPanel[5];
    readonly TextBlock etat=Libelle("",13.5,Texte);
    bool sale;
    readonly Canvas racine=new Canvas{Width=Largeur,Height=Hauteur};
    public Fenetre(Profil source){
        profil=source;
        using(Stream s=Ressource("Style.xaml")) Resources=(ResourceDictionary)XamlReader.Load(s);
        Title="Yo-kai Watch 3   •   PC Launcher";
        
        TextOptions.SetTextFormattingMode(this,TextFormattingMode.Ideal);
        SnapsToDevicePixels=true;
        UseLayoutRounding=true;
        WindowStartupLocation=WindowStartupLocation.CenterScreen;
        ResizeMode=ResizeMode.CanMinimize;
        double fit=Math.Min(1,Math.Min((SystemParameters.WorkArea.Width-22)/Largeur,(SystemParameters.WorkArea.Height-56)/Hauteur));
        SizeToContent=SizeToContent.WidthAndHeight;
        Content=new Viewbox{Width=Math.Floor(Largeur*fit),Height=Math.Floor(Hauteur*fit),Stretch=Stretch.Uniform,Child=racine};
        Background=racine.Background=Couleur(Papier);
        CartePostale();
        var menu=LigneDe(82,103,127,134,115,-1);
        Dans(racine,menu,Gauche+20,0,Largeur-Gauche-40,82);
        Dans(racine,new Border{Background=Couleur(Ligne)},Gauche,82,Largeur-Gauche,1);
        var titres=new[]{"Display","Controls","Audio","Files","Game"};
        var glyphs=new[]{"\uE7F4","\uE7FC","\uE767","\uE8B7","\uE80F"};
        for(int i=0;i<5;i++){
            int numero=i;
            var lien=Bouton(titres[i],()=>Montrer(numero));
            lien.Margin=new Thickness(3,14,3,14);
            lien.Padding=new Thickness(1);
            var h=Horizontal();
            FrameworkElement pic;
            string thumb=profil.Art("Tab"+i+".png");
            if(File.Exists(thumb))pic=ImageJeu(thumb);
            else pic=new TextBlock{Text=glyphs[i],FontFamily=new FontFamily("Segoe MDL2 Assets"),TextAlignment=TextAlignment.Center,FontSize=18,Padding=new Thickness(0,4,0,0),Foreground=Couleur(Ciel)};
            pic.Width=pic.Height=27;pic.Clip=new RectangleGeometry(new Rect(0,0,27,27),6,6);
            h.Children.Add(pic);
            Placer(h,Libelle(titres[i],15,Encre,true),0,7);
            lien.Content=h;
            onglets[i]=lien;
            Case(menu,(i+1)%5,lien);
            pages[i]=new StackPanel();
            zone.Children.Add(pages[i]);
        }
        Dans(racine,zone,Gauche+32,97,Largeur-Gauche-64,437);
        Affichage(pages[0]);Commandes(pages[1]);Son(pages[2]);Fichiers(pages[3]);LanguesJeu(pages[4]);
        Dans(racine,new Border{Background=Couleur(Ligne)},Gauche,546,Largeur-Gauche,1);
        var def=Bouton("Defaults",Reinitialiser);def.ToolTip="Restore recommended settings and keep your saves";
        Dans(racine,def,Gauche+32,562,122,42);
        etat.TextAlignment=TextAlignment.Center;
        Dans(racine,new Border{Child=etat},Gauche+164,560,223,46);
        var appliquer=Bouton("Save",()=>Enregistrer(false));
        Peindre(appliquer,true);
        Dans(racine,appliquer,Largeur-192,562,160,42);
        MiseAJour(false);Montrer(0);
        KeyDown+=(s,e)=>{
            if(e.Key==Key.Escape){Close();return;}
            if(e.Key==Key.S && Keyboard.Modifiers==ModifierKeys.Control){Essayer(()=>Enregistrer(false));e.Handled=true;}
        };
        Closing+=(s,e)=>{
            if(busy){e.Cancel=true;return;}
            if(!sale)return;
            var r=MessageBox.Show(this,"Save changes before closing?","Yo-kai Watch 3",
              MessageBoxButton.YesNoCancel,MessageBoxImage.Question);
            if(r==MessageBoxResult.Cancel)e.Cancel=true;
            if(r==MessageBoxResult.Yes){Essayer(()=>Enregistrer(false));e.Cancel=sale;}
        };
    }
    void CartePostale(){
        var v=new Canvas{Background=Couleur(Encre),ClipToBounds=true};
        Dans(racine,v,0,0,Gauche,Hauteur);
        bool art=new[]{"Town.jpg","Friends.png","Title.png"}.All(x=>File.Exists(profil.Art(x)));
        if(art){
        var paysage=ImageJeu(profil.Art("Town.jpg"),Stretch.UniformToFill);
        Dans(v,paysage,0,0,Gauche,473);
        Dans(v,new Border{Background=Fondu("#00153268","#E719254B")},0,285,Gauche,187);
        // Keep the framing artwork in its original proportions.
        var amis=ImageJeu(profil.Art("Friends.png"),Stretch.Uniform,new Int32Rect(0,0,1600,956));
        // A diagonal double rule separates the skyline from the cropped art.
        amis.Clip=Geometry.Parse("M0,40 L448,4 L448,268 L0,268 Z");
        Dans(v,amis,-18,190,Gauche+36,268);
        foreach(var c in new[]{Encre,"#FFD343"}){
            var filet=new Border{Background=Couleur(c)};
            Dans(v,filet,-20,c==Encre?205:207,Gauche+42,c==Encre?8:4);
            filet.RenderTransform=new RotateTransform(-4.59,224,0);
        }
        }else Brand(v);
        var rideau=new Border{Background=Couleur(Encre)};
        Dans(v,rideau,-18,443,Gauche+36,212);
        rideau.RenderTransform=new RotateTransform(-3,210,0);
        var ligne=new Border{Background=Couleur("#F6CF3A")};
        Dans(v,ligne,-9,443,Gauche+28,5);
        ligne.RenderTransform=new RotateTransform(-3,210,0);
        for(int j=0;j<14;j++)for(int i=0;i<27;i++){
            double x=i*16+(j%2)*8,y=455+j*15;
            var c=new Ellipse{Fill=Couleur("#153F86DF")};Dans(v,c,x,y,6,6);
        }
        if(art){var logo=ImageJeu(profil.Art("Title.png"));
        logo.Effect=new DropShadowEffect{BlurRadius=4,ShadowDepth=3,Opacity=.38,Color=Colors.Black};
        Dans(v,logo,18,11,Gauche-36,206);}
        var jouer=Bouton("Play",()=>Enregistrer(true),"Jouer");
        var contenu=Horizontal();
        var triangle=new Polygon{Points=new PointCollection{new Point(0,0),new Point(17,11),new Point(0,22)},Fill=Couleur(Encre),VerticalAlignment=VerticalAlignment.Center};
        contenu.Children.Add(triangle);
        var nom=Titre("Play",28);nom.FontFamily=new FontFamily("Segoe UI Black");
        Placer(contenu,nom,-2,10);
        jouer.Content=contenu;
        if(profil.Draft){nom.Text="Settings only";nom.FontSize=22;jouer.IsEnabled=false;}
        jouer.ToolTip="Save and play. Hold Ctrl for a one-time compatibility session.";
        Dans(v,jouer,52,profil.Draft?481:465,Gauche-104,77);
        if(!profil.Draft){
            var hint=Horizontal();
            hint.HorizontalAlignment=HorizontalAlignment.Center;
            hint.Children.Add(Libelle("Low FPS? Hold",16,"#FFFFFF",true));
            hint.Children.Add(new Border{
                Background=Couleur("#FFDA37"),CornerRadius=new CornerRadius(5),
                Padding=new Thickness(7,1,7,2),Margin=new Thickness(6,0,6,0),
                Child=Libelle("Ctrl",15,Encre,true)
            });
            hint.Children.Add(Libelle("and click Play.",16,"#FFFFFF",true));
            AutomationProperties.SetHelpText(jouer,"Low FPS? Hold Ctrl and click Play for a one-time compatibility session.");
            Dans(v,new Border{Child=hint,ToolTip=jouer.ToolTip},20,548,Gauche-40,29);
        }
        var ligneEtat=Horizontal();
        var voyant=new Ellipse{Fill=Couleur("#6EE9A8"),Height=9,Width=9};
        ligneEtat.Children.Add(voyant);
        var legende=Libelle("",14,"#E1EDFF",true);
        Placer(ligneEtat,legende,0,9);
        ligneEtat.HorizontalAlignment=HorizontalAlignment.Center;
        Dans(v,new Border{Child=ligneEtat},20,profil.Draft?569:583,Gauche-40,25);
        legende.Text=Kit.labels[profil.Selection]+"   ·   "+Kit.codes[profil.Selection]+"   ·   "+Modes[profil.Mode];
    }
    void Montrer(int choix){
        if(ecoute>=0){ecoute=-1;MiseAJour(false);}
        for(int i=0;i<5;i++){
            bool actif=i==choix;
            Button b=onglets[i];
            b.Background=Couleur(actif?"#E2EEFE":Papier);
            b.BorderBrush=Couleur(actif?"#91BCE8":Papier);
            ((TextBlock)((StackPanel)b.Content).Children[1]).Foreground=Couleur(actif?"#09579B":Texte);
            AutomationProperties.SetItemStatus(b,actif?"Selected":"");
            pages[i].Visibility=actif?Visibility.Visible:Visibility.Collapsed;
        }
    }
    void Reinitialiser(){
        foreach(string k in new[]{"window_height","resolution","hd_textures","hd_focus","smooth_edges","hd_movies","frame_interpolation","vsync",
            "volume","mono","mute_in_background","audio_latency","fullscreen","single_screen","widescreen","fusion",
            "smart_layout","picture_in_picture","swap_screens","hud_size","camera_zoom","filter"})profil.Reglages.Remove(k);
        foreach(string k in profil.Reglages.Keys.Where(k=>k.StartsWith("key_")||k.StartsWith("pad_")).ToArray())profil.Reglages.Remove(k);
        MiseAJour();
    }
    void Enregistrer(bool lancer){
        profil.Set("window_height",1080);profil.Set("resolution",5);
        profil.Set("widescreen",true);profil.Set("fusion",true);profil.Set("smart_layout",true);
        profil.Set("picture_in_picture",false);profil.Set("swap_screens",false);
        foreach(var k in new[]{"single_screen","fullscreen","smooth_edges","hd_focus","frame_interpolation","vsync"})
            if(!profil.Reglages.ContainsKey(k))profil.Set(k,true);
        profil.Set("hd_textures",profil.Mode<=1&&profil.Oui("hd_textures",true));
        profil.Set("hd_movies",profil.Mode==0&&profil.Oui("hd_movies",true));
        if(profil.Draft)profil.Pending=new Dictionary<string,string>(profil.Reglages);else Kit.Save(profil.Reglages);
        sale=false;etat.Text=profil.Draft?"Applies after build":"Settings saved";etat.Foreground=Couleur("#126748");
        if(lancer)StartGame();
    }
}
}

