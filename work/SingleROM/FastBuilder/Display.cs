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
        var onglet=Libelle("Screen layout",16.3,Encre,true);Case(ecran,0,onglet);
        var option=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        Choix(option,new[]{"Single","Dual"},null,()=>profil.Oui("single_screen",true)?0:1,n=>profil.Set("single_screen",n==0),32);
        Case(ecran,1,option);p.Children.Add(ecran);
        Trait(p,2);
        Interrupteur(p,"fullscreen","Fullscreen","Press F11 to toggle windowed mode.",true,41);
        Trait(p);
        Interrupteur(p,"hd_textures","HD textures","Characters, environments, text and menus.",profil.Mode<=1,41).IsEnabled=profil.Mode<=1;
        Trait(p);
        Interrupteur(p,"hd_focus","Adaptive sharpening","Bring out fine lines in HD close-ups.",true,41);
        Trait(p);
        Interrupteur(p,"smooth_edges","3D anti-aliasing","Smooth the edges of models and scenery.",true,41);
        Trait(p);
        Interrupteur(p,"hd_movies","HD movies","Enhanced video with original audio.",profil.Mode<=0,41).IsEnabled=profil.Mode<=0;
        Trait(p);
        Interrupteur(p,"frame_interpolation","60 FPS interpolation","Adds intermediate frames when the GPU can keep up.",true,41);
        Trait(p);
        Interrupteur(p,"vsync","Vertical sync","Reduce screen tearing.",true,41);
    }
    void Son(StackPanel p){
        var titre=LigneDe(37,-1,90);
        Case(titre,0,Titre("Game volume",20));
        var valeur=Libelle("",18,Ciel,true);valeur.HorizontalAlignment=HorizontalAlignment.Right;Case(titre,1,valeur);
        p.Children.Add(titre);
        var curseur=new Slider{Minimum=0,Maximum=100,SmallChange=1,LargeChange=5,TickFrequency=1,IsSnapToTickEnabled=true,
                              IsMoveToPointEnabled=true,Height=34,Margin=new Thickness(0,12,0,12)};
        AutomationProperties.SetName(curseur,"Game volume");
        bool reglage=false;
        actualiser.Add(delegate{
            reglage=true;curseur.Value=profil.Nombre("volume",100);reglage=false;
            valeur.Text=Convert.ToInt32(curseur.Value)+" %";
        });
        curseur.ValueChanged+=(s,e)=>{if(!reglage){profil.Set("volume",Convert.ToInt32(curseur.Value));MiseAJour();}};
        p.Children.Add(curseur);
        Trait(p,3);
        Interrupteur(p,"mute_in_background","Mute in background","Mute the game while another window is in focus.",false,62);
        Trait(p);
        Interrupteur(p,"mono","Mono audio","Combine the left and right channels.",false,62);
        Trait(p);
        Section(p,"Audio buffer",14);
        Choix(p,new[]{"Short","Normal","Long"},null,()=>profil.Nombre("audio_latency",1),n=>profil.Set("audio_latency",n),40);
        Placer(p,Aide("If you hear crackling, try a longer buffer. The game uses your Windows audio output device."),9);
    }
}
}
