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

    void Affichage(StackPanel p){
        var mode=LigneDe(68,88,-1,104);
        var icone=new Canvas{Width=64,Height=46,VerticalAlignment=VerticalAlignment.Center};
        Dans(icone,new Rectangle{RadiusX=5,RadiusY=5,Stroke=Couleur("#FCFCFF"),StrokeThickness=2.6},3,2,58,34);
        Dans(icone,new Rectangle{Fill=Couleur("#FCFCFF")},30.5,35,3,7);
        Dans(icone,new Rectangle{RadiusX=1.5,RadiusY=1.5,Fill=Couleur("#FCFCFF")},21,41,22,3);
        Dans(icone,new Rectangle{RadiusX=2,RadiusY=2,Fill=Fondu("#5CD6FF","#2080C8",130)},8,7,48,24);
        Case(mode,0,icone);
        var format=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        format.Children.Add(Libelle("Full HD",21,"#FFFFFF",true));
        format.Children.Add(Libelle("1920 × 1080 pixels",14.5,"#CBE4FF"));
        Case(mode,1,format);
        var ratio=Libelle("16 ∶ 9",17,Encre,true); ratio.HorizontalAlignment=HorizontalAlignment.Center;
        Case(mode,2,new Border{Background=Couleur("#FFDA32"),Height=33,Width=68,CornerRadius=new CornerRadius(10),Child=ratio});
        Placer(p,new Border{Background=Fondu("#153361","#1D487E",8),CornerRadius=new CornerRadius(14),Child=mode},0,0,7);
        var ecran=LigneDe(42,-1,292);
        var onglet=Libelle("Présentation",16.3,Encre,true);Case(ecran,0,onglet);
        var option=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        Choix(option,new[]{"Écran unique","Deux écrans"},null,()=>profil.Oui("single_screen",true)?0:1,n=>profil.Set("single_screen",n==0),32);
        Case(ecran,1,option);p.Children.Add(ecran);
        Trait(p,2);
        Interrupteur(p,"fullscreen","Plein écran","F11 permet de revenir en fenêtre.",true,41);
        Trait(p);
        Interrupteur(p,"hd_textures","Textures HD","Personnages, décors, polices et interface.",true,41);
        Trait(p);
        Interrupteur(p,"hd_focus","Netteté adaptative","Renforce les traits fins sur les gros plans en HD.",true,41);
        Trait(p);
        Interrupteur(p,"smooth_edges","Anticrénelage 3D","Adoucit les bords des modèles et du décor avec le GPU.",true,41);
        Trait(p);
        Interrupteur(p,"hd_movies","Cinématiques HD","Films améliorés avec la bande-son d’origine.",true,41);
        Trait(p);
        Interrupteur(p,"frame_interpolation","Fluidité jusqu’à 60 images/s","Images intermédiaires selon la charge du GPU.",false,41);
        Trait(p);
        Interrupteur(p,"vsync","Synchronisation verticale","Réduit les déchirures d’image.",true,41);
    }
    void Son(StackPanel p){
        var titre=LigneDe(37,-1,90);
        Case(titre,0,Titre("Volume du jeu",20));
        var valeur=Libelle("",18,Ciel,true);valeur.HorizontalAlignment=HorizontalAlignment.Right;Case(titre,1,valeur);
        p.Children.Add(titre);
        var curseur=new Slider{Minimum=0,Maximum=100,SmallChange=1,LargeChange=5,TickFrequency=1,IsSnapToTickEnabled=true,
                              IsMoveToPointEnabled=true,Height=34,Margin=new Thickness(0,12,0,12)};
        AutomationProperties.SetName(curseur,"Volume du jeu");
        bool reglage=false;
        actualiser.Add(delegate{
            reglage=true;curseur.Value=profil.Nombre("volume",100);reglage=false;
            valeur.Text=Convert.ToInt32(curseur.Value)+" %";
        });
        curseur.ValueChanged+=(s,e)=>{if(!reglage){profil.Set("volume",Convert.ToInt32(curseur.Value));MiseAJour();}};
        p.Children.Add(curseur);
        Trait(p,3);
        Interrupteur(p,"mute_in_background","Couper le son en arrière-plan","Active le silence quand une autre fenêtre est au premier plan.",false,62);
        Trait(p);
        Interrupteur(p,"mono","Audio mono","Regroupe les canaux gauche et droit.",false,62);
        Trait(p);
        Section(p,"Mémoire tampon",14);
        Choix(p,new[]{"Courte","Normale","Longue"},null,()=>profil.Nombre("audio_latency",1),n=>profil.Set("audio_latency",n),40);
        Placer(p,Aide("Si tu entends des craquements, essaie une mémoire tampon plus longue. La sortie audio utilise le périphérique choisi dans Windows."),9);
    }
    void Fichiers(StackPanel p){
        Section(p,"Cartouche européenne",1);
        var row=LigneDe(53,-1,135);
        var nom=Libelle("",14,Texte,true);nom.Margin=new Thickness(0,0,9,0);
        Case(row,0,nom);
        var choisir=Bouton("Parcourir…",()=>Parcourir());choisir.Height=36;Case(row,1,choisir);
        actualiser.Add(()=>{nom.Text=String.IsNullOrEmpty(profil.Cartouche)?"Aucune cartouche détectée":Chemin.GetFileName(profil.Cartouche);nom.ToolTip=profil.Cartouche;});
        p.Children.Add(row);
        var detail=Aide("",13.5);
        actualiser.Add(delegate{
            int n=profil.Selection;
            detail.Text=n<0?"Sélectionne ta cartouche dans l’onglet Jeu.":"Édition "+Profil.Produits[n]+"   ·   "+
                Profil.NumeroEdition(n).ToUpperInvariant()+"   ·   Textes et voix en "+Profil.Libelles[n];
        });
        Placer(p,detail,0,0,11);
        Trait(p,3);
        Ressources(p);
        Trait(p);
        Section(p,"Ouvrir un dossier");
        var g=new UniformGrid{Rows=2,Columns=2,Height=110,Margin=new Thickness(-5,5,-5,9)};
        var noms=new[]{"Parties en cours","Copies de secours","Captures d’écran","Journaux"};
        var rep=new[]{"games","sauvegardes","captures","journaux"};
        for(int i=0;i<4;i++){
            int n=i;
            var b=Bouton(noms[i],()=>OuvrirDossier(Chemin.Combine(profil.Donnees,rep[n])));
            b.Margin=new Thickness(5,5,5,5);g.Children.Add(b);
        }
        p.Children.Add(g);
        Placer(p,Aide("Une copie de la partie existante est créée au démarrage du jeu. Quitte le jeu avant de modifier les fichiers de sauvegarde.",14),4);
    }
    bool Parcourir(int attendu=-1){
        var choix=new OpenFileDialog{Title=attendu>=0?"Choisir la cartouche "+Profil.Produits[attendu]:"Choisir une cartouche européenne",Multiselect=false,CheckFileExists=true,
                                    Filter="Cartouche compatible (*.3ds, *.cci, *.cxi)|*.3ds;*.cci;*.cxi"};
        if(choix.ShowDialog(this)!=true)return false;
        int id=Profil.Edition(choix.FileName);
        if(id<0)throw new ArgumentException("We need a readable European copy of Yo-kai Watch 3.");
        if(attendu>=0&&attendu!=id)throw new ArgumentException("Tu as choisi "+Profil.Langues[id]+" ("+Profil.Produits[id]+"). Choisis "+Profil.Langues[attendu]+" ("+Profil.Produits[attendu]+").");
        profil.Cartouche=choix.FileName;
        profil.Explorer(Chemin.GetDirectoryName(choix.FileName));MiseAJour();
        return true;
    }
    void OuvrirDossier(string path){
        if(profil.Test)return;
        Directory.CreateDirectory(path);
        Process.Start(new ProcessStartInfo(path){UseShellExecute=true});
    }
}
}
