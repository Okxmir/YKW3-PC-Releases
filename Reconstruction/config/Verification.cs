using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;

namespace YW3PC {
internal static class Verification {
    public const string Liste="SHA256SUMS.txt";
    static string LireChemin(string dossier,string nom) {
        string[] parties=nom.Split('/');
        if(nom.Contains("..")||parties.Length>3||Path.IsPathRooted(nom)||
           !Regex.IsMatch(nom,@"\A[A-Za-z0-9._/-]+\z")||
           !Regex.IsMatch(nom,@"\A(?:(?:HD(?:/Commun)?|Licences|Outils|Documentation(?:/Images)?)/)?[A-Za-z0-9_-][A-Za-z0-9._-]*\.(?:exe|dll|txt|zip|html|yhd|yht|yhv|yvc|yhp|png|md|json|ps1|py)\z"))
            throw new InvalidDataException("Unexpected path in the file list.");
        string chemin=dossier;
        foreach(string mot in parties){
            if(mot.Length==0||mot=="."||mot.EndsWith("."))throw new InvalidDataException("Ambiguous path in the list.");
            chemin=Path.Combine(chemin,mot);
            if((File.GetAttributes(chemin)&FileAttributes.ReparsePoint)!=0)
                throw new InvalidDataException("Unverifiable link in the installation.");
        }
        if(!File.Exists(chemin))throw new FileNotFoundException("File missing in the installation.",nom);
        return chemin;
    }
    public static int Lire(string dossier,CancellationToken annuler,IProgress<int> progression,bool temoin=false) {
        string fichier=LireChemin(dossier,Liste);
        if(new FileInfo(fichier).Length>1048576)throw new InvalidDataException("Invalid checklist.");
        var inventaire=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
        var noms=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        long taille=0;
        foreach(string ligne in File.ReadLines(fichier,Encoding.ASCII)){
            annuler.ThrowIfCancellationRequested();
            if(!Regex.IsMatch(ligne,@"\A[a-f0-9]{64}  [A-Za-z0-9._/-]+\z"))
                throw new InvalidDataException("Unreadable checklist.");
            string nom=ligne.Substring(66);
            if(!noms.Add(nom)||nom.Equals(Liste,StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Double name in the file list.");
            string chemin=LireChemin(dossier,nom);
            long octets=new FileInfo(chemin).Length;
            if(octets<1)throw new InvalidDataException("Empty file   "+nom);
            taille=checked(taille+octets);
            inventaire.Add(chemin,ligne.Substring(0,64));
        }
        if(taille==0)throw new InvalidDataException("Empty checklist.");
        if(!temoin){
            bool separe=noms.Contains("HD/Commun/interface.yhd");
            foreach(string nom in new[]{"YoKaiWatch3.exe","Configurer.exe","Fabrication.zip","INSTALLATION.txt","Guide.html","Documentation/RAPPORT.md",
                separe?"HD/Commun/polices.yhd":"HD/Enseignes.yhp"})
                if(!noms.Contains(nom))throw new InvalidDataException("Incomplete list   "+nom);
            int images=0,films=0,temps=0,variantes=0,retouches=0;
            foreach(string nom in noms){
                if(!nom.StartsWith("HD/"))continue;
                if(separe && (!nom.StartsWith("HD/Commun/")||nom.Contains("_0103_")))
                    throw new InvalidDataException("Language specific resource in the common lot.");
                if(nom.EndsWith(".yhd"))images++;
                if(nom.EndsWith(".yhv"))films++;
                if(nom.EndsWith(".yht"))temps++;
                if(nom.EndsWith(".yvc"))variantes++;
                if(nom.EndsWith(".yhp"))retouches++;
                if((nom.EndsWith(".yht")||nom.EndsWith(".yvc")) &&
                    !noms.Contains(nom.Substring(0,nom.Length-4)+".yhv"))
                    throw new InvalidDataException("Associated film missing   "+nom);
            }
            if(images!=14||films!=(separe?7:8)||temps!=(separe?7:8)||variantes!=(separe?4:5)||retouches!=(separe?0:1))throw new InvalidDataException("List of incomplete packages.");
        }
        byte[] tampon=new byte[1048576];
        long lus=0;int precedent=-1;
        foreach(var entree in inventaire){
            annuler.ThrowIfCancellationRequested();
            using(var h=SHA256.Create())
            using(var f=new FileStream(entree.Key,FileMode.Open,FileAccess.Read,FileShare.Read,tampon.Length,FileOptions.SequentialScan)){
                int n;
                while((n=f.Read(tampon,0,tampon.Length))>0){
                    annuler.ThrowIfCancellationRequested();
                    h.TransformBlock(tampon,0,n,tampon,0);lus+=n;
                    int ratio=(int)Math.Min(99.0,100.0*lus/taille);
                    if(ratio>precedent&&progression!=null){progression.Report(ratio);precedent=ratio;}
                }
                h.TransformFinalBlock(tampon,0,0);
                if(!BitConverter.ToString(h.Hash).Replace("-","").Equals(entree.Value,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("File has changed   "+Path.GetFileName(entree.Key));
            }
        }
        if(taille!=lus)throw new IOException("A file changed during the control.");
        if(progression!=null)progression.Report(100);
        return inventaire.Count;
    }
}
public sealed partial class Fenetre {
    CancellationTokenSource verification;
    Button verifier;
    TextBlock controle;
    string inventaire;
    bool fermee;
    void Ressources(StackPanel p){
        var ligne=LigneDe(76,-1,88,10,108);
        var infos=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        Case(ligne,0,infos);
        infos.Children.Add(Titre("Ressources locales",18));
        controle=Libelle("",14,Texte);
        actualiser.Add(delegate{
            if(verification!=null)return;
            int n=profil.Selection;
            bool pret=Depot.Pret(profil,n);
            if(profil.Multilingue&&!pret)
                inventaire=n<0?"Sélectionne la cartouche dans Jeu":"Pack "+profil.Langue+" à installer dans Jeu";
            else inventaire=String.Format("{0} packs   ·   {1}/8 films HD   ·   {2} retouches",profil.Packs,profil.Films,profil.Lettrages);
            controle.Text=inventaire;
            controle.Foreground=Couleur(pret&&profil.Packs==(profil.Multilingue?15:14)&&profil.Films==8&&profil.Lettrages>0&&profil.Variantes==5?Texte:"#9A4012");
            controle.ToolTip=String.Format("{0}/5 suppléments vidéo détectés. Vérification du dossier commun et du pack sélectionné s’il est installé.",profil.Variantes);
        });
        Placer(infos,controle,4);
        string guide=Path.Combine(profil.Racine,"Guide.html");
        var ouvrir=Bouton("Guide",()=>{
            if(!profil.Test)Process.Start(new ProcessStartInfo(guide){UseShellExecute=true});
        });
        ouvrir.ToolTip="Voir le guide illustré et comparer les images HD dans le navigateur";
        ouvrir.IsEnabled=File.Exists(guide);
        ouvrir.Height=36;Case(ligne,1,ouvrir);
        verifier=Bouton("Vérifier",()=>VerifierInstallation());
        verifier.IsEnabled=File.Exists(Path.Combine(profil.Racine,Verification.Liste));
        verifier.ToolTip=verifier.IsEnabled?"Contrôler les fichiers installés sans modifier tes parties. L’opération peut prendre quelques minutes.":"Liste de contrôle absente de ce dossier";
        ToolTipService.SetShowOnDisabled(verifier,true);
        verifier.Height=36;Case(ligne,3,verifier);
        p.Children.Add(ligne);
        Closed+=(s,e)=>{fermee=true;if(verification!=null)verification.Cancel();};
    }

    async void VerifierInstallation(){
        if(verification!=null){verification.Cancel();return;}
        var source=new CancellationTokenSource();
        verification=source;
        var racine=profil.Racine;
        try{
            verifier.Content="Annuler";
            System.Windows.Automation.AutomationProperties.SetName(verifier,"Annuler la vérification");
            controle.Foreground=Couleur(Ciel);
            controle.Text="Vérification en cours…";
            var progression=new Progress<int>(n=>{
                if(!fermee&&verification==source&&!source.IsCancellationRequested)
                    controle.Text=String.Format("Vérification des fichiers    ·    {0} %",n);
            });
            int choix=profil.Selection;
            bool local=profil.Multilingue && choix>=0 &&
                Directory.Exists(profil.DossierLangue(Profil.Codes[choix]));
            int count=await Task.Run(()=>Verification.Lire(racine,source.Token,progression)
               +(local?Depot.Verifier(profil,choix,source.Token):0));
            if(fermee)return;
            controle.Foreground=Couleur("#12624D");
            controle.Text=String.Format("{0} fichiers vérifiés    ·    {1}",count,local?"Socle + "+Profil.Langues[choix]:"Socle conforme");
        }catch(OperationCanceledException){
            if(!fermee){controle.Foreground=Couleur(Texte);controle.Text="Contrôle annulé    ·    Fichiers inchangés";}
        }catch(Exception e){
            if(fermee)return;
            controle.Foreground=Couleur("#9A4012");
            controle.Text="Vérification incomplète";
            MessageBox.Show(this,e.Message+"\n\nSi un fichier manque ou a changé, extrais le ZIP dans un nouveau dossier et conserve le dossier Donnees de ton installation actuelle.",
                "Vérifier l’installation",MessageBoxButton.OK,MessageBoxImage.Warning);
        }finally{
            verification=null;source.Dispose();
            if(!fermee){verifier.Content="Vérifier";System.Windows.Automation.AutomationProperties.SetName(verifier,"Vérifier");}
        }
    }

    static void EssaiVerification(string dossier,List<string> bilan) {
        string baseTest=Path.Combine(dossier,"Vérification");
        Directory.CreateDirectory(baseTest);
        string fichier=Path.Combine(baseTest,"a.txt");
        string manifeste=Path.Combine(baseTest,Verification.Liste);
        File.WriteAllBytes(fichier,Encoding.ASCII.GetBytes("abc"));
        const string ligne="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad  ";
        File.WriteAllText(manifeste,ligne+"a.txt\r\n",Encoding.ASCII);
        var aucun=CancellationToken.None;
        if(Verification.Lire(baseTest,aucun,null,true)!=1)throw new IOException("Verification test");
        string supplements=Path.Combine(dossier,"Suppléments");
        string hd=Path.Combine(supplements,"HD");
        Directory.CreateDirectory(hd);
        File.Copy(fichier,Path.Combine(hd,"Enseignes.yhp"));
        File.Copy(fichier,Path.Combine(hd,"ouverture.yvc"));
        File.WriteAllText(Path.Combine(supplements,Verification.Liste),
            ligne+"HD/Enseignes.yhp\r\n"+ligne+"HD/ouverture.yvc\r\n",Encoding.ASCII);
        if(Verification.Lire(supplements,aucun,null,true)!=2)throw new IOException("Test of HD supplements");
        bilan.Add("Both supplement formats are allowed in the checklist.");
        bool arret=false;
        try{Verification.Lire(baseTest,new CancellationToken(true),null,true);}
        catch(OperationCanceledException){arret=true;}
        if(!arret)throw new IOException("Annulation");
        string mauvais=Path.Combine(dossier,"Corruption");
        Directory.CreateDirectory(mauvais);
        File.WriteAllText(Path.Combine(mauvais,"a.txt"),"autre",Encoding.ASCII);
        File.Copy(manifeste,Path.Combine(mauvais,Verification.Liste));
        bool erreur=false;
        try{Verification.Lire(mauvais,aucun,null,true);}catch(InvalidDataException){erreur=true;}
        if(!erreur)throw new IOException("Difference in content not detected");
        string sortie=Path.Combine(dossier,"Chemin");
        Directory.CreateDirectory(sortie);
        File.WriteAllText(Path.Combine(sortie,Verification.Liste),ligne+"../a.txt\r\n",Encoding.ASCII);
        erreur=false;
        try{Verification.Lire(sortie,aucun,null,true);}catch(InvalidDataException){erreur=true;}
        if(!erreur)throw new IOException("Chemin non local");
        bilan.Add("SHA-256, cancellation, difference detection and non-local path controlled.");
    }
}
}
