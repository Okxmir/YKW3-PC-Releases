// End-to-end exercise. The control executable is a private copy
// and isolated from the installation. No events are sent to the office.
using System;
using System.IO;
using System.Diagnostics;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;
using YW3PC;
using System.Windows.Threading;
using System.Linq;

static class ControleLancement {
    static Button Bouton(DependencyObject parent,string titre) {
        var b=parent as Button;
        if(b!=null && AutomationProperties.GetName(b)==titre)return b;
        foreach(object child in LogicalTreeHelper.GetChildren(parent)){
            var elem=child as DependencyObject;
            if(elem==null)continue;
            var found=Bouton(elem,titre);
            if(found!=null)return found;
        }
        return null;
    }
    [STAThread] public static int Main(string[] args) {
        try {
            var root=AppDomain.CurrentDomain.BaseDirectory;
            string dest=Path.Combine(root,"Donnees");
            string control=Environment.GetEnvironmentVariable("YW2_CONTROL");
            if(args.Length!=1 || !Profil.Compatible(args[0]) ||
               !File.Exists(Path.Combine(root,"essai.local")) || Directory.Exists(dest) ||
               dest!=Environment.GetEnvironmentVariable("YKW3_TEST_DATA") ||
               !Directory.Exists(control) || !File.Exists(Path.Combine(control,"cmd")))
                throw new InvalidOperationException("Control profile.");
            var app=new Application();
            app.ShutdownMode=ShutdownMode.OnExplicitShutdown;
            SynchronizationContext.SetSynchronizationContext(new DispatcherSynchronizationContext());
            var profil=new Profil(root,null);
            int i=Profil.Edition(args[0]);
            profil.Explorer(Path.GetDirectoryName(args[0]));
            profil.Sources[i]=args[0];
            var fen=new Fenetre(profil);
            var langue=Bouton(fen,Profil.Langues[i]);
            if(langue==null || !langue.IsEnabled)throw new Exception("Bouton de langue introuvable.");
            langue.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            if(profil.Selection!=i || profil.Cartouche!=args[0])throw new Exception("Mauvaise cartouche.");
            bool avant=Depot.Pret(profil,i);
            if(!profil.Multilingue || profil.Packs!=(avant?15:14) || profil.Films!=(avant?8:7))
                throw new Exception("Inventory of the launcher.");
            Console.WriteLine("Edition "+profil.Code+" préinstallée="+avant);
            var jouer=Bouton(fen,"Jouer");
            if(jouer==null || !jouer.IsEnabled)throw new Exception("Commande Jouer introuvable.");
            jouer.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            if(!File.Exists(profil.Fichier)){
                var frame=new DispatcherFrame();
                var fin=DateTime.UtcNow.AddSeconds(360);
                var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(100)};
                timer.Tick+=(s,e)=>{if(File.Exists(profil.Fichier)||DateTime.UtcNow>fin)frame.Continue=false;};
                timer.Start();
                Dispatcher.PushFrame(frame);
                timer.Stop();
            }
            if(!File.Exists(profil.Fichier))throw new Exception("Enregistrement impossible.");
            var apres=new Profil(root,null);
            if(apres.Selection!=i||apres.Cartouche!=args[0]||apres.Nombre("language",-1)!=i+1||
               !Depot.Pret(apres,i)||apres.Packs!=15||apres.Films!=8||apres.Variantes!=5||apres.Lettrages==0)
                throw new Exception("Le pack actif et l'édition ne concordent pas.");
            var dirs=Directory.GetDirectories(Path.Combine(root,"HD","Langues"));
            if(dirs.Length!=1 || Path.GetFileName(dirs[0])!=profil.Code)
                throw new Exception("Non-selective installation.");
            DateTime limite=DateTime.UtcNow.AddSeconds(35);
            while(DateTime.UtcNow<limite){
                foreach(var proc in Process.GetProcessesByName("YoKaiWatch3")){
                    using(proc){
                        try{
                            if(!String.Equals(proc.MainModule.FileName,profil.Jeu,StringComparison.OrdinalIgnoreCase))continue;
                            // Keep the process handle open until ExitCode has been read.
                            IntPtr handle=proc.Handle;
                            File.WriteAllText(Path.Combine(control,"pid"),proc.Id.ToString());
                            Console.WriteLine("Clic Jouer, processus x64 "+proc.Id);
                            proc.WaitForExit();
                            Console.WriteLine("Fin, code "+proc.ExitCode);
                            return proc.ExitCode;
                        }
                        catch(InvalidOperationException ex){Console.Error.WriteLine(ex.Message);}
                    }
                }
                Thread.Sleep(100);
            }
            throw new Exception("No playing process of this folder.");
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
