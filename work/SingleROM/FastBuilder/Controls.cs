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

    const string Encre="#192949", Texte="#475A77", Ciel="#1065B7", Papier="#FFFCF5", Ligne="#DAE1EA";
    static SolidColorBrush Couleur(string code) {
        SolidColorBrush b=(SolidColorBrush)new BrushConverter().ConvertFromString(code);
        b.Freeze();return b;
    }
    static LinearGradientBrush Fondu(string a,string b,double angle=90) {
        return new LinearGradientBrush((Color)ColorConverter.ConvertFromString(a),(Color)ColorConverter.ConvertFromString(b),angle);
    }
    static TextBlock Libelle(string texte,double taille=16,string couleur=Encre,bool gras=false) {
        return new TextBlock {Text=texte,FontFamily=new FontFamily(gras?"Segoe UI Semibold":"Segoe UI"),
            FontSize=taille,Foreground=Couleur(couleur),VerticalAlignment=VerticalAlignment.Center,TextTrimming=TextTrimming.CharacterEllipsis};
    }
    static TextBlock Titre(string texte,double taille=23) {
        var t=Libelle(texte,taille,Encre,true);t.FontWeight=FontWeights.Bold;
        t.FontFamily=new FontFamily("Segoe UI");return t;
    }
    static TextBlock Aide(string texte,double taille=14) {
        var t=Libelle(texte,taille,Texte);t.TextWrapping=TextWrapping.Wrap;
        t.LineHeight=taille*1.41;return t;
    }
    static FrameworkElement Dans(Canvas p,FrameworkElement obj,double x,double y,double w,double h) {
        obj.Width=w;obj.Height=h;Canvas.SetLeft(obj,x);Canvas.SetTop(obj,y);p.Children.Add(obj);
        return obj;
    }
    static FrameworkElement Placer(Panel p,FrameworkElement e,double y=0,double x=0,double bas=0){
        e.Margin=new Thickness(x,y,0,bas);p.Children.Add(e);return e;
    }
    static StackPanel Horizontal(){
        return new StackPanel {Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};
    }
    static Grid LigneDe(double h,params double[] tailles) {
        var g=new Grid{Height=h};
        foreach(double w in tailles)g.ColumnDefinitions.Add(new ColumnDefinition{Width=w<0?new GridLength(-w,GridUnitType.Star):new GridLength(w)});
        return g;
    }
    static void Case(Grid g,int i,UIElement e){Grid.SetColumn(e,i);g.Children.Add(e);}
    static Stream Ressource(string nom){
        var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(nom);
        if(s==null)throw new FileNotFoundException(nom);
        return s;
    }
    static BitmapSource Visuel(string nom,Int32Rect? coupe=null){
        using(Stream s=File.OpenRead(nom)){
            var img=new BitmapImage();
            img.BeginInit();img.CacheOption=BitmapCacheOption.OnLoad;
            img.StreamSource=s;img.EndInit();img.Freeze();
            if(coupe.HasValue){var crop=new CroppedBitmap(img,coupe.Value);crop.Freeze();return crop;}
            return img;
        }
    }
    static Image ImageJeu(string nom,Stretch mode=Stretch.Uniform,Int32Rect? coupe=null){
        var im=new Image{Source=Visuel(nom,coupe),Stretch=mode};
        RenderOptions.SetBitmapScalingMode(im,BitmapScalingMode.HighQuality);
        return im;
    }
    Button Bouton(string titre,Action fonction,string style="Normal"){
        var b=new Button{Content=titre,Style=(Style)Resources[style],MinWidth=10};
        AutomationProperties.SetName(b,titre);
        b.Click+=(sender,e)=>Essayer(fonction);
        return b;
    }
    void Essayer(Action a) {
        try{a();}catch(Exception e){
            
            MessageBox.Show(this,e.Message,"Yo-kai Watch 3",MessageBoxButton.OK,MessageBoxImage.Warning);
        }
    }
    static void Peindre(Button b,bool actif,bool sombre=false) {
        b.Foreground=Couleur(actif?"#FFFFFF":Encre);
        b.Background=Couleur(actif?(sombre?Encre:Ciel):"#FFFFFF");
        b.BorderBrush=Couleur(actif?(sombre?Encre:Ciel):"#BAC6D7");
    }
    readonly List<Action> actualiser=new List<Action>();
    void MiseAJour(bool modifie=true){
        foreach(var f in actualiser)f();
        if(modifie){etat.Text="Unsaved changes";etat.Foreground=Couleur(Texte);sale=true;}
    }
    void Choix(Panel p,string[] titres,string[] details,Func<int> valeur,Action<int> choisir,int hauteur=57,bool changer=true){
        var g=new UniformGrid{Rows=1,Columns=titres.Length,Height=hauteur,Margin=new Thickness(-4,6,-4,9)};
        for(int i=0;i<titres.Length;i++){
            int n=i;
            var bouton=Bouton(titres[i],()=>{choisir(n);MiseAJour(changer);});
            bouton.Padding=new Thickness(3,3,3,3);
            bouton.Margin=new Thickness(4,0,4,0);
            var col=new StackPanel();
            var nom=Libelle(titres[i],details==null?15.5:16.5,Encre,true);
            nom.HorizontalAlignment=HorizontalAlignment.Center;col.Children.Add(nom);
            var desc=Libelle(details==null?"":details[i],13.5);
            if(details!=null){desc.HorizontalAlignment=HorizontalAlignment.Center;col.Children.Add(desc);}
            bouton.Content=col;
            actualiser.Add(delegate{
                bool ok=valeur()==n;Peindre(bouton,ok,true);
                nom.Foreground=Couleur(ok?"White":Encre);desc.Foreground=Couleur(ok?"#C9E9FF":Texte);
                AutomationProperties.SetItemStatus(bouton,ok?"Sélectionné":"");
            });
            g.Children.Add(bouton);
        }
        p.Children.Add(g);
    }
    CheckBox Interrupteur(Panel p,string cle,string titre,string aide,bool def,double hauteur=52) {
        var cb=new CheckBox{Style=(Style)Resources["Interrupteur"],Height=hauteur,HorizontalAlignment=HorizontalAlignment.Stretch};
        AutomationProperties.SetName(cb,titre);
        var col=new StackPanel();
        col.Children.Add(Libelle(titre,16.3,Encre,true));
        if(!String.IsNullOrEmpty(aide))col.Children.Add(Libelle(aide,13.3,Texte));
        cb.Content=col;
        actualiser.Add(()=>cb.IsChecked=profil.Oui(cle,def));
        cb.Click+=(sender,e)=>{profil.Set(cle,cb.IsChecked==true);MiseAJour();};
        p.Children.Add(cb);return cb;
    }
    static void Trait(Panel p,double marge=1){
        p.Children.Add(new Border{Height=1,Background=Couleur(Ligne),Margin=new Thickness(0,marge,0,marge)});
    }
    static void Section(Panel p,string titre,double top=12){
        Placer(p,Titre(titre,18),top,0,3);
    }
}
}
