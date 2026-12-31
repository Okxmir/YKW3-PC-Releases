using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Automation;
using System.Windows.Media;
using System.Windows.Shapes;
using Microsoft.Win32;
using Chemin = System.IO.Path;
using System.Threading;
using System.Threading.Tasks;

namespace YW3PC {
public sealed partial class Fenetre {
    readonly Button[] editions=new Button[5];
    readonly bool[] prets=new bool[5];
    CancellationTokenSource transfert;
    Border volet;
    TextBlock titreTransfert,detailTransfert;
    ProgressBar barre;
    void LanguesJeu(StackPanel p){
        var tete=LigneDe(35,-1,142);
        Case(tete,0,Titre("Langue du jeu",22));
        var ajout=Bouton("Ajouter un jeu…",()=>Parcourir());
        ajout.Height=34;Case(tete,1,ajout);
        p.Children.Add(tete);
        Placer(p,Aide("Choisis l’édition pour les textes, les voix et les textures HD.",14.5),4,0,9);
        // Keep the five titles accessible directly with the keyboard. Every
        // row has an explicit state and a radio indicator independent of colour.
        foreach(int i in new[]{1,0,3,4,2}){
            int n=i;
            var bouton=Bouton(Profil.Langues[n],()=>ChoisirEdition(n));
            bouton.Height=54;
            bouton.Margin=new Thickness(0,0,0,6);
            bouton.Padding=new Thickness(0);
            editions[n]=bouton;
            var row=LigneDe(49,39,134,193,166);
            row.Width=532;
            var centre=new Grid{Width=19,Height=19,HorizontalAlignment=HorizontalAlignment.Left};
            var anneau=new Ellipse{StrokeThickness=1.5};
            var pastille=new Ellipse{Height=10,Width=10};
            centre.Children.Add(anneau);centre.Children.Add(pastille);
            Case(row,0,centre);
            var titre=Libelle(Profil.Langues[n],17,Encre,true);
            var source=Libelle("",14,Texte);
            var etiq=Libelle("",13.5,Encre,true);
            etiq.HorizontalAlignment=HorizontalAlignment.Center;
            var fond=new Border{Child=etiq,CornerRadius=new CornerRadius(14),Height=28,
                                HorizontalAlignment=HorizontalAlignment.Right,Padding=new Thickness(12,0,12,0)};
            Case(row,1,titre);Case(row,2,source);Case(row,3,fond);
            bouton.Content=row;
            actualiser.Add(delegate{
                bool ok=profil.Selection==n;
                bool valide=Profil.Edition(profil.Sources[n])==n;
                prets[n]=valide&&Depot.Pret(profil,n);
                bouton.Background=Couleur(ok?"#153C77":"#FFFFFF");
                bouton.BorderBrush=Couleur(ok?"#103262":"#BECDE2");
                titre.Foreground=Couleur(ok?"#FFFFFF":Encre);
                source.Foreground=Couleur(ok?"#DAEAFF":Texte);
                source.Text=valide?"Cartouche "+Profil.Produits[n]:"Édition "+Profil.Produits[n];
                bouton.ToolTip=valide?profil.Sources[n]:"Ajouter le fichier personnel de cette édition";
                anneau.Stroke=Couleur(ok?"#FFDB3A":"#8BA0B9");
                pastille.Fill=Couleur(ok?"#FFDB3A":"Transparent");
                etiq.Text=!valide?"Ajouter…":prets[n]?"HD installé":"HD  ·  "+Depot.Taille(n);
                etiq.Foreground=Couleur(!valide?"#405D7E":prets[n]?"#0D654B":"#694812");
                fond.Background=Couleur(!valide?"#E8EFF8":prets[n]?"#D6F8EC":"#FFF0C4");
                AutomationProperties.SetItemStatus(bouton,(ok?"Sélectionné, ":"")+source.Text+", "+etiq.Text);
            });
            p.Children.Add(bouton);
        }
        var bas=LigneDe(59,-1,143);
        var ligne=Aide("",13.5);
        ligne.Margin=new Thickness(0,0,12,0);
        actualiser.Add(delegate{
            int n=profil.Selection;
            ligne.Text=n<0?"Ajoute le fichier de ton jeu pour commencer.":
                prets[n]?"Textures et cinématiques prêtes. Chaque édition conserve ses propres sauvegardes.":
                "Au premier lancement, seul le pack "+Profil.Libelles[n]+" sera installé. Les fichiers communs sont déjà inclus.";
        });
        Case(bas,0,ligne);
        var dossier=Bouton("Source des packs",ChoisirDossier);
        dossier.ToolTip="Choisir le dossier local ou l’adresse HTTPS des packs privés.";
        dossier.Height=35;Case(bas,1,dossier);
        p.Children.Add(bas);
    }
    void ChoisirEdition(int n){
        if(Profil.Edition(profil.Sources[n])!=n){
            if(!Parcourir(n))return;
        }else profil.Choisir(n);
        MiseAJour();
    }
    void ChoisirDossier(){
        var fen=new Window {Owner=this,Title="Source des packs HD",ResizeMode=ResizeMode.NoResize,
            WindowStartupLocation=WindowStartupLocation.CenterOwner,Width=552,SizeToContent=SizeToContent.Height,
            ShowInTaskbar=false,Background=Couleur(Papier),Resources=Resources};
        var p=new StackPanel{Margin=new Thickness(23)};
        fen.Content=p;
        p.Children.Add(Titre("Emplacement des packs HD",20));
        Placer(p,Aide("Indique le dossier Packs ou son adresse HTTPS privée. Laisse ce champ vide pour la détection automatique.",14),8);
        var chemin=new TextBox{Text=Depot.Reglage(profil),MinHeight=36,VerticalContentAlignment=VerticalAlignment.Center,
            Padding=new Thickness(8,0,8,0),FontSize=14};
        AutomationProperties.SetName(chemin,"Emplacement");
        Placer(p,chemin,13);
        var hint=Libelle(Depot.Description(profil),12.5);
        hint.ToolTip=hint.Text;
        Placer(p,hint,5);
        var pied=LigneDe(40,135,-1,105,9,119);
        var ouvrir=Bouton("Parcourir…",()=>{
            var choix=new OpenFileDialog{Title="Choisir le catalogue du dossier Packs",CheckFileExists=true,
                Filter="Catalogue des packs (Catalogue-HD.txt)|Catalogue-HD.txt|Texture localisée (Traduction.yhd)|Traduction.yhd"};
            if(choix.ShowDialog(fen)!=true)return;
            string rep=Chemin.GetDirectoryName(choix.FileName);
            if(choix.FileName.EndsWith(".yhd",StringComparison.OrdinalIgnoreCase))rep=Chemin.GetDirectoryName(rep);
            chemin.Text=rep;
        });
        var quitter=Bouton("Annuler",()=>fen.Close());quitter.IsCancel=true;
        var ok=Bouton("Enregistrer",()=>{Depot.Definir(profil,chemin.Text.Trim());fen.Close();MiseAJour(false);});
        ok.IsDefault=true;Peindre(ok,true);
        Case(pied,0,ouvrir);Case(pied,2,quitter);Case(pied,4,ok);Placer(p,pied,18);
        fen.ShowDialog();
    }
    void Attente(){
        var cadre=new Grid();
        var p=new StackPanel{Margin=new Thickness(28)};
        titreTransfert=Titre("",21);p.Children.Add(titreTransfert);
        detailTransfert=Libelle("",14,Texte);Placer(p,detailTransfert,12);
        barre=new ProgressBar{Minimum=0,Maximum=1000,Height=11,Foreground=Couleur("#147BC8")};
        Placer(p,barre,13,0,12);
        var pied=LigneDe(36,-1,105);
        Case(pied,0,Libelle("Ta sauvegarde reste dans son dossier.",13.5));
        Case(pied,1,Bouton("Annuler",()=>{if(transfert!=null)transfert.Cancel();}));
        p.Children.Add(pied);
        cadre.Children.Add(new Border{Background=Couleur(Papier),CornerRadius=new CornerRadius(19),Child=p,
            Width=490,VerticalAlignment=VerticalAlignment.Center,HorizontalAlignment=HorizontalAlignment.Center});
        volet=new Border{Background=Couleur("#A3112440"),Visibility=Visibility.Collapsed,Child=cadre};
        Dans(racine,volet,0,0,Largeur,Hauteur);
    }
    void PreparerJeu(){
        if(transfert!=null||verification!=null)return;
        if(!Profil.Compatible(profil.Cartouche)){Montrer(4);if(!Parcourir())return;}
        if(!profil.Test&&profil.JeuEnCours())throw new InvalidOperationException("Close the current game before changing edition.");
        if(Depot.Pret(profil,profil.Selection)){Enregistrer(true);return;}
        if(!profil.Multilingue)throw new IOException("Le dossier HD\\Commun est absent. Vérifie l’installation de base.");
        if(profil.Test)throw new InvalidOperationException("Profile reserved for tests without installation.");
        InstallerEtJouer();
    }
    async void InstallerEtJouer(){
        int n=profil.Selection;
        var rec=new CancellationTokenSource();
        transfert=rec;
        foreach(UIElement el in racine.Children) if(el!=volet)el.IsEnabled=false;
        titreTransfert.Text="Installation HD   ·   "+profil.Langue;
        detailTransfert.Text="Vérification de la source…";
        barre.Value=0;volet.Visibility=Visibility.Visible;
        bool pret=false;
        try{
            var prog=new Progress<Avancement>(a=>{
                if(transfert==rec){barre.Value=a.PourMille;detailTransfert.Text=a.Texte;}
            });
            await Task.Run(()=>Depot.Installer(profil,n,rec.Token,prog),rec.Token);
            rec.Token.ThrowIfCancellationRequested();
            profil.Inventaire();
            if(!Depot.Pret(profil,n))throw new IOException("Control of the pack after installation failed.");
            pret=true;
        }catch(OperationCanceledException){}
        catch(Exception ex){if(!fermee)MessageBox.Show(this,ex.Message+"\n\nVérifie la source des packs dans l’onglet Jeu.",
            "Installation HD",MessageBoxButton.OK,MessageBoxImage.Warning);}
        finally{
            transfert=null;rec.Dispose();volet.Visibility=Visibility.Collapsed;
            foreach(UIElement el in racine.Children)if(el!=volet)el.ClearValue(UIElement.IsEnabledProperty);
            MiseAJour(false);
        }
        if(pret&&!fermee)Essayer(()=>Enregistrer(true));
    }
}
}
