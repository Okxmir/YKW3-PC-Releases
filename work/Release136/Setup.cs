using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Threading.Tasks;
using System.Windows.Threading;
using Microsoft.Win32;
using Paths=System.IO.Path;

namespace YW3PC {
public sealed class Profil {
    public Dictionary<string,string> Reglages=Kit.Settings();
    public string Cartouche;
    public bool Draft;
    public Dictionary<string,string> Pending;
    public int Selection=-1, Mode;
    public Profil(){
        var path=Paths.Combine(Kit.store,"LastGame.txt");
        if(!File.Exists(path))return;
        var lines=File.ReadAllLines(path);
        int mode;
        if(lines.Length!=2||!int.TryParse(lines[1],out mode)||mode<0||mode>2)return;
        try{
            int i=Kit.Detect(lines[0]);
            Cartouche=lines[0]; Mode=mode;
            if(File.Exists(Kit.Module(i)))Selection=i;
        }catch(IOException){}catch(UnauthorizedAccessException){}
    }
    public string Art(string name){return Paths.Combine(Kit.store,"Artwork",Kit.ids[Selection],name);}
    public string Lire(string key,string alt){string v;return Reglages.TryGetValue(key,out v)?v:alt;}
    public int Nombre(string key,int alt){int v;return Int32.TryParse(Lire(key,""),out v)?v:alt;}
    public bool Oui(string key,bool alt){return Nombre(key,alt?1:0)!=0;}
    public void Set(string key,int val){Reglages[key]=val.ToString();}
    public void Set(string key,bool val){Set(key,val?1:0);}
}
public sealed partial class Fenetre {
    static readonly string[] Modes={"Full HD","Textures only","Original"};
    internal bool Built,SwitchPage;
    bool busy,compacting;
    void Open(string path){
        if(!File.Exists(path))Directory.CreateDirectory(path);
        Process.Start(new ProcessStartInfo(path){UseShellExecute=true});
    }
    void OpenLog(){
        string path=Paths.Combine(Kit.store,"Build.log");
        if(File.Exists(path))Open(path);else MessageBox.Show(this,"Your log will appear once the build starts.");
    }
    void Fichiers(StackPanel p){
        Section(p,"Game files",4);
        var label=Libelle(Paths.GetFileName(profil.Cartouche),16,Encre,true); label.ToolTip=profil.Cartouche;
        Placer(p,label,7);Placer(p,Aide(Kit.root),5,0,14);Trait(p);
        Section(p,"Open a folder");
        var folders=new UniformGrid{Rows=3,Columns=2,Height=181,Margin=new Thickness(-5,5,-5,9)};
        var paths=new[]{"","Data","Data/games","Data/Backups","Assets","Data/Logs"};
        var labels=new[]{"Installation","Settings & data","Saved games","Backups","HD assets","Game logs"};
        for(int i=0;i<paths.Length;i++){
            int n=i;var b=Bouton(labels[i],()=>Open(Paths.Combine(Kit.root,paths[n])));
            b.Margin=new Thickness(5);folders.Children.Add(b);
        }
        p.Children.Add(folders);
        Placer(p,Aide("The game backs up existing saves at startup. Close the game before restoring or moving your saves."),8);
        var log=Bouton("Open build log",OpenLog);log.Height=38;Placer(p,log,13);
    }
    void LanguesJeu(StackPanel p){
        Section(p,"Your cartridge",4);
        Placer(p,Titre(Kit.labels[profil.Selection]+"   ·   "+Kit.codes[profil.Selection],26),8);
        Placer(p,Aide("Game text, voices and localized artwork follow this edition. To use another language, select its matching cartridge in the builder."),8,0,15);
        Trait(p);Section(p,"Graphics");
        var pack=new PackSpace(profil.Selection,profil.Mode);
        var graphics=Titre(Modes[profil.Mode]+(profil.Mode==2?"":"   ·   "+pack.Summary),22);
        graphics.ToolTip=pack.Details+"\n"+pack.Hint;
        Placer(p,graphics,4);
        Placer(p,Aide(pack.MissingReference>0?"Open Builder to finish generating the selected HD files.":new[]{"HD textures and movies are available in Display.","HD textures are available. Use the builder to add HD movies.","Using original graphics. Use the builder to generate HD assets."}[profil.Mode]),6,0,19);
        Trait(p);
        Interrupteur(p,"discord_presence","Discord Rich Presence","Show your game mode and elapsed time on Discord while playing.",true,55);
        Trait(p,5);
        var change=Bouton("Open Builder",()=>{Enregistrer(false);SwitchPage=true;Close();});
        change.IsEnabled=!profil.Draft;Peindre(change,true);change.Height=46;Placer(p,change,8);
        Placer(p,Aide("Completed packs are reused. Only your selected edition is built."),12);
    }
    async void StartGame(){
        if(busy)return;
        busy=true;IsEnabled=false;etat.Text="Starting game…";
        Kit.progress=(n,msg)=>Dispatcher.BeginInvoke(new Action(()=>{
            if(n==100)WindowState=WindowState.Minimized;else if(n>=0)etat.Text=msg;
        }));
        bool recovery=(System.Windows.Input.Keyboard.Modifiers & System.Windows.Input.ModifierKeys.Control)!=0;
        try{
            for(;;){
                try{
                    await Task.Run(()=>Kit.Prepare(profil.Cartouche,profil.Selection,profil.Mode,true,recovery));
                    etat.Text="Game closed";
                    break;
                }catch(Kit.GameStopped ex){
                    WindowState=WindowState.Normal;
                    etat.Text="Game closed";
                    if(recovery){
                        MessageBox.Show(this,ex.Message+"\nCompatibility mode was already active. Please share the latest session log from Data\\Logs.","Launcher",MessageBoxButton.OK,MessageBoxImage.Warning);
                        break;
                    }
                    var reply=MessageBox.Show(this,ex.Message+
                        "\n\nTry compatibility mode for this session?\n\nWindowed display, lower render resolution, VSync on, original movies and no interpolation or edge smoothing. Your HD textures and saved settings are kept.\n\nYou can also hold Ctrl when clicking Play.",
                        "Launcher",MessageBoxButton.YesNo,MessageBoxImage.Warning,MessageBoxResult.No);
                    if(reply!=MessageBoxResult.Yes)break;
                    recovery=true;
                    etat.Text="Starting compatibility mode…";
                }
            }
        }

        catch(Exception ex){WindowState=WindowState.Normal;MessageBox.Show(this,ex.GetBaseException().Message,"Launcher");etat.Text="Check build log";}
        finally{Kit.progress=null;busy=false;IsEnabled=true;WindowState=WindowState.Normal;}
    }

    // Original instrument illustration, also used without an HD pack.
    void Brand(Canvas c){
        c.Background=Fondu("#103667","#171D44",68);
        for(int row=0;row<20;row++)for(int col=0;col<14;col++){
            double w=Math.Max(2,8-row*.3);
            Dans(c,new Ellipse{Fill=Couleur("#1737A9FD")},col*32+(row%2)*16,row*29,w,w);
        }
        var mark=Libelle("YO-KAI WATCH",36,"#FFFFFF",true);
        mark.FontFamily=new FontFamily("Segoe UI Black");mark.FontStyle=FontStyles.Italic;
        Dans(c,mark,37,31,307,62);
        var three=Libelle("3",60,"#FFDA31",true);three.FontFamily=mark.FontFamily;three.FontStyle=FontStyles.Italic;
        Dans(c,three,329,15,56,89);
        var tag=Libelle("P C    E D I T I O N",14,"#7FE9F3",true);tag.TextAlignment=TextAlignment.Center;
        Dans(c,tag,0,91,412,24);
        var dial=new Canvas{Width=412,Height=320};
        Dans(c,dial,0,129,412,320);
        Action<int,string,string,int> circle=(r,fill,line,width)=>Dans(dial,new Ellipse{Fill=Couleur(fill),Stroke=Couleur(line),StrokeThickness=width},206-r,160-r,2*r,2*r);
        circle(191,"#00000000","#283C85D3",1);circle(166,"#00000000","#32479ED8",1);
        circle(134,"#101D44","#0B1835",6);circle(124,"#165288","#A6F5FF",6);
        for(int i=0;i<48;i++){
            var tick=new Rectangle{Fill=Couleur(i%4==0?"#FBFEFF":"#80C8E6"),RadiusX=2,RadiusY=2};
            Dans(dial,tick,204,44,4,i%4==0?13:6);
            tick.RenderTransform=new RotateTransform(i*7.5,2,116);
        }
        circle(99,"#12244D","#3495D6",3);
        string[] colors={"#FF6862","#FF9640","#FFDF42","#AEE865","#37E2BB","#27D3F8","#53A3FF","#8E86FF","#F286D2","#FF697C"};
        for(int i=0;i<10;i++){
            var wedge=new System.Windows.Shapes.Path{Fill=Couleur(colors[i]),Data=Geometry.Parse("M 181,74 A 90,90 0 0 1 231,74 L 222,105 A 57,57 0 0 0 190,105 Z"),RenderTransform=new RotateTransform(36*i,206,160)};
            dial.Children.Add(wedge);
        }
        for(int i=0;i<4;i++){
            var star=new System.Windows.Shapes.Path{Fill=Couleur(i%2==0?"#FFDB3A":"#8CF5FF"),Data=Geometry.Parse("M 0,17 Q 15,15 17,0 Q 19,15 34,17 Q 19,19 17,34 Q 15,19 0,17")};
            Dans(dial,star,new[]{46,325,342,36}[i],new[]{33,218,49,195}[i],34,34);
        }
        var hand=new System.Windows.Shapes.Path{Fill=Couleur("#FFFFFF"),Stroke=Couleur(Encre),StrokeThickness=3,Data=Geometry.Parse("M 152,206 L 197,151 L 283,85 L 215,169 Z")};
        dial.Children.Add(hand);circle(19,"#FFCE29","#0F173B",4);circle(8,"#FFFFFF","#FF8D00",2);
    }
    readonly Button[] cards=new Button[3];
    TextBlock name,edition,space,workspaceHint,nativeLine,renderLine,elapsed;
    Button run,browse,settings;
    Fenetre dialog;
    Dictionary<string,string> pending;
    Border fill;
    int lang=-1,mode,code,hd;
    string rom;
    readonly Stopwatch clock=new Stopwatch();
    public Fenetre(Profil source,bool builder){
        profil=source;
        using(Stream s=Ressource("Style.xaml"))Resources=(ResourceDictionary)System.Windows.Markup.XamlReader.Load(s);
        Title="Yo-kai Watch 3   •   PC Builder";
        WindowStartupLocation=WindowStartupLocation.CenterScreen;ResizeMode=ResizeMode.CanMinimize;
        double scale=Math.Min(1,Math.Min((SystemParameters.WorkArea.Width-24)/Largeur,(SystemParameters.WorkArea.Height-58)/Hauteur));
        SizeToContent=SizeToContent.WidthAndHeight; UseLayoutRounding=true;
        Content=new Viewbox{Width=Math.Floor(Largeur*scale),Height=Math.Floor(Hauteur*scale),Child=racine};
        Background=racine.Background=Couleur(Papier);
        var brand=new Canvas{ClipToBounds=true};
        Dans(racine,brand,0,0,Gauche,Hauteur);Brand(brand);
        Dans(brand,new Border{Background=Couleur("#FFDA32"),RenderTransform=new RotateTransform(-3,206,0)},-10,461,432,5);
        var caption=Libelle("1920 × 1080",29,"#FFFFFF",true);caption.TextAlignment=TextAlignment.Center;
        Dans(brand,caption,0,495,412,42);
        var details=Libelle("Single screen    /    Windows x64",16,"#A6DDF9",true);details.TextAlignment=TextAlignment.Center;
        Dans(brand,details,0,540,412,29);
        int x=Gauche+34,w=Largeur-x-34;
        Dans(racine,Titre("Build your game",30),x,20,w,44);
        Dans(racine,Libelle("Select a European cartridge. Its language is detected automatically.",15,Texte),x,68,w,23);
        Dans(racine,new Border{CornerRadius=new CornerRadius(12),Background=Brushes.White,BorderBrush=Couleur("#BCCDE1"),BorderThickness=new Thickness(1.3)},x,111,w,84);
        name=Libelle("Drop a .3ds file here",17,Encre,true);Dans(racine,name,x+16,122,w-162,29);
        edition=Libelle("Full 4 GiB cartridge required",14,Texte);Dans(racine,edition,x+16,152,w-160,27);
        browse=Bouton("Browse…",Browse);Peindre(browse,true,true);Dans(racine,browse,x+w-131,132,114,42);
        Dans(racine,Titre("Graphics",18),x,212,180,28);
        for(int i=0;i<3;i++){
            int n=i;var b=cards[i]=Bouton(Modes[i],()=>Choose(n));b.Padding=new Thickness(4);
            var col=new StackPanel();
            var top=Libelle(Modes[i],17,Encre,true);top.HorizontalAlignment=HorizontalAlignment.Center;col.Children.Add(top);
            var sub=Libelle(new[]{"Textures + movies","Original movies","No upscaling"}[i],13.5,Texte);
            sub.HorizontalAlignment=HorizontalAlignment.Center;Placer(col,sub,3);b.Content=col;
            Dans(racine,b,x+i*190,251,180,74);
        }
        space=Libelle("",14,Encre,true);Dans(racine,space,x,329,w,22);
        workspaceHint=Libelle("",13,Texte);Dans(racine,workspaceHint,x,350,w,22);
        Dans(racine,new Border{Background=Couleur(Ligne)},x,374,w,1);
        nativeLine=Libelle("Ready to build",15.5,Encre,true);Dans(racine,nativeLine,x,379,w,23);
        renderLine=Libelle("Launcher and game folder open when finished.",14,Texte);Dans(racine,renderLine,x,403,w,22);
        Dans(racine,new Border{Background=Couleur("#DFE7F2"),CornerRadius=new CornerRadius(5)},x,434,w,8);
        fill=new Border{Background=Fondu("#0874CD","#08BDAF",0),CornerRadius=new CornerRadius(5)};Dans(racine,fill,x,434,0,8);
        elapsed=Libelle("",14,Texte);Dans(racine,elapsed,x,448,180,24);
        remaining=Libelle("",14,Ciel,true);remaining.TextAlignment=TextAlignment.Right;
        remaining.ToolTip="Estimated from the current processing rate. May change as the workload varies.";
        Dans(racine,remaining,x+180,448,w-180,24);
        var output=Bouton("Output folder",Kit.OpenFolder);Dans(racine,output,x,482,139,36);
        bool compactAvailable=Kit.CanCompact();
        var folder=Libelle(Kit.root,14,Texte);folder.ToolTip=Kit.root;
        folder.TextTrimming=TextTrimming.CharacterEllipsis;
        Dans(racine,folder,x+151,482,w-151-(compactAvailable?150:0),36);
        if(compactAvailable){
            var compact=Bouton("Compact HD",CompactHD);
            compact.ToolTip="Reduce existing HD files without rendering them again.";
            Dans(racine,compact,x+w-139,482,139,36);
        }
        var log=Bouton("Build log",OpenLog);Dans(racine,log,x,545,113,46);
        settings=Bouton("Settings",SettingsDialog);Dans(racine,settings,x+124,545,113,46);
        settings.ToolTip="Choose settings to apply when this build finishes.";
        run=Bouton("Build game",Build);Peindre(run,true);run.FontSize=18;Dans(racine,run,x+275,541,285,53);
        var timer=new DispatcherTimer{Interval=TimeSpan.FromSeconds(1)};
        timer.Tick+=(s,e)=>{if(busy)ShowTime();};
        clock.Reset();timer.Start();Closed+=(s,e)=>timer.Stop();
        Closing+=(s,e)=>{if(busy){e.Cancel=true;MessageBox.Show(this,"Wait for the current build to finish before closing.");}};
        AllowDrop=true;
        DragOver+=(s,e)=>{e.Effects=!busy&&e.Data.GetDataPresent(DataFormats.FileDrop)?DragDropEffects.Copy:DragDropEffects.None;e.Handled=true;};
        Drop+=(s,e)=>{var files=e.Data.GetData(DataFormats.FileDrop) as string[];if(!busy&&files!=null&&files.Length==1)SelectRom(files[0]);};
        Choose(source.Mode);
        nativeLine.Text="Select a cartridge to begin";
        if(source.Cartouche!=null)SelectRom(source.Cartouche);
        else{var files=Directory.GetFiles(Kit.root,"*.3ds");if(files.Length==1)SelectRom(files[0]);}
    }
    void Finish(){
        if(pending!=null)Essayer(()=>Kit.Save(pending));
        Close();
    }
    void SettingsDialog(){
        if(lang<0)return;
        var current=new Profil{Cartouche=rom,Mode=mode,Selection=lang,Draft=true};
        if(pending!=null)current.Reglages=new Dictionary<string,string>(pending);
        else if(current.Mode!=profil.Mode||profil.Selection<0){current.Set("hd_textures",mode!=2);current.Set("hd_movies",mode==0);}
        dialog=new Fenetre(current){Owner=this};
        try{dialog.ShowDialog();}finally{
            dialog=null;
            if(current.Pending!=null)pending=current.Pending;
            if(Built)Finish();
        }
    }
    void Browse(){
        var dlg=new OpenFileDialog{Title="Choose a European cartridge",Filter="Nintendo 3DS cartridge|*.3ds;*.cci",CheckFileExists=true};
        if(dlg.ShowDialog(this)==true)SelectRom(dlg.FileName);
    }
    internal void SelectRom(string path){
        try{
            lang=Kit.Detect(path);rom=path;name.Text=Paths.GetFileName(path);name.ToolTip=path;
            edition.Text=Kit.labels[lang]+"   ·   "+Kit.codes[lang]+"   ·   4 GiB";edition.Foreground=Couleur("#00755D");
            nativeLine.Text="Ready to build";
        }catch(Exception e){lang=-1;rom=null;nativeLine.Text="Select a supported cartridge";name.Text="Choose another file";edition.Text=e.Message;edition.ToolTip=e.Message;edition.Foreground=Couleur("#B43C30");}
        Choose(mode);
    }
    void Choose(int n){
        if(pending!=null && mode!=n){pending["hd_textures"]=n==2?"0":"1";pending["hd_movies"]=n==0?"1":"0";}
        mode=n;
        if(!Built&&!busy)elapsed.Text=remaining.Text="";
        for(int i=0;i<3;i++){
            var card=cards[i];card.Background=Couleur(i==mode?"#E2F2FF":"#FFFFFF");card.BorderBrush=Couleur(i==mode?"#0874CD":"#B4C0D4");
            var top=(TextBlock)((StackPanel)card.Content).Children[0];
            top.Text=(i==mode?"✓  ":"")+Modes[i];top.Foreground=Couleur(i==mode?"#075DAD":Encre);
        }
        var pack=new PackSpace(lang,n);
        string disk="Free space unavailable";
        try{
            var drive=new DriveInfo(Paths.GetPathRoot(Kit.root));
            disk=(drive.AvailableFreeSpace/1000000000d).ToString("N1")+" GB free";
        }catch(IOException){}catch(UnauthorizedAccessException){}catch(ArgumentException){}
        space.Text=pack.Summary+"     ·     "+disk;
        workspaceHint.Text=pack.Details;
        space.ToolTip=workspaceHint.ToolTip=pack.Hint;

        settings.IsEnabled=run.IsEnabled=lang>=0;run.Content=lang>=0&&lang==profil.Selection&&mode==profil.Mode&&rom==profil.Cartouche?"Check & open launcher":"Build game";
    }
    TextBlock remaining;
    // Negative = unknown, zero = this queue has drained, positive = absolute
    // deadline on the monotonic build clock. Parallel queues overlap.
    double nativeEnd,renderEnd,downloadEnd;
    static string Duration(double value){
        var t=TimeSpan.FromSeconds(Math.Max(0,Math.Ceiling(value)));
        return String.Format("{0:00}:{1:00}:{2:00}",(long)t.TotalHours,t.Minutes,t.Seconds);
    }
    void ShowTime(){
        double now=clock.Elapsed.TotalSeconds;
        elapsed.Text="Elapsed:  "+Duration(Math.Floor(now));
        if(compacting){remaining.Text="";return;}
        string prefix="Time remaining:  ";
        if(Built){remaining.Text=prefix+"00:00:00";return;}
        if(downloadEnd>now && renderEnd<0){
            remaining.Text="Download remaining:  ~"+Duration(downloadEnd-now);
            return;
        }
        double deadline=Math.Max(nativeEnd,renderEnd);
        if(nativeEnd<0||renderEnd<0)remaining.Text=prefix+"Calculating…";
        else if(deadline==0)remaining.Text=prefix+"Finishing…";
        else if(deadline<=now)remaining.Text=prefix+"Recalculating…";
        else remaining.Text=prefix+"~"+Duration(deadline-now);
    }
    internal void ResetTime(){
        nativeEnd=-1;renderEnd=mode==2?0:-1;downloadEnd=0;
        clock.Restart();ShowTime();
    }
    internal void Update(int n,string msg){
        if(n<0){
            int seconds;
            if(!int.TryParse(msg,out seconds)||seconds<0)return;
            double end=seconds>0?clock.Elapsed.TotalSeconds+seconds:0;
            if(n==-1)nativeEnd=end;
            else if(n==-2)renderEnd=end;
            else if(n==-3)downloadEnd=end;
            ShowTime();return;
        }
        if(n==100){fill.Width=560;nativeLine.Text="Build complete";renderLine.Text=msg;return;}
        if(n<=26){nativeLine.Text=msg;code=Math.Max(code,n);}
        else{renderLine.Text=msg;hd=Math.Max(hd,n-26);}
        fill.Width=560*Math.Min(.99,mode==2?code/26d:(code+hd)/100d);
    }
    async void CompactHD(){
        if(busy || MessageBox.Show(this,
            "Compress existing HD textures and movies for all installed languages?\n\n"+
            "Each pack is verified before replacement. Allow up to 8 GiB of working space. "+
            "Keep this version or newer to read compact packs.",
            "Compact HD",MessageBoxButton.OKCancel,MessageBoxImage.Question)!=MessageBoxResult.OK)return;
        compacting=busy=true;IsEnabled=false;AllowDrop=false;fill.Width=0;
        nativeLine.Text="Compressing HD files";renderLine.Text="Checking installed packs…";
        ResetTime();
        Kit.progress=(n,msg)=>Dispatcher.BeginInvoke(new Action(()=>{
            fill.Width=560*Math.Max(0,Math.Min(100,n))/100d;renderLine.Text=msg;
        }));
        try{await Task.Run(()=>Kit.CompactHD());nativeLine.Text="HD check complete";}
        catch(Exception e){
            nativeLine.Text="Compression stopped";renderLine.Text="See the build log for details.";
            MessageBox.Show(this,e.GetBaseException().Message,"Compact HD",MessageBoxButton.OK,MessageBoxImage.Warning);
        }finally{
            Kit.progress=null;compacting=busy=false;clock.Stop();IsEnabled=true;AllowDrop=true;
            Choose(mode);elapsed.Text="Elapsed:  "+Duration(Math.Floor(clock.Elapsed.TotalSeconds));
        }
    }
    internal async void Build(){
        if(lang<0||busy)return;
        if(!File.Exists(Paths.Combine(Kit.root,"Launcher.exe"))||!File.Exists(Paths.Combine(Kit.root,"Engine.exe"))){
            MessageBox.Show(this,"Extract the complete ZIP before building. Keep Launcher.exe and Engine.exe with Builder.exe.","PC Builder");
            return;
        }
        busy=true;run.IsEnabled=browse.IsEnabled=AllowDrop=false;
        foreach(var b in cards)b.IsEnabled=false;
        code=hd=0;fill.Width=0;ResetTime();run.Content="Building…";renderLine.Text=mode==2?"Using original graphics":"Preparing HD files…";
        Kit.progress=(n,msg)=>Dispatcher.BeginInvoke(new Action(()=>Update(n,msg)));
        try{await Task.Run(()=>Kit.Prepare(rom,lang,mode,false));Built=true;}
        catch(Exception e){
            var reason=e.GetBaseException().Message;
            nativeLine.Text="Build stopped";renderLine.Text=reason;
            MessageBox.Show(this,reason,"PC Builder",MessageBoxButton.OK,MessageBoxImage.Warning);
        }finally{
            busy=false;Kit.progress=null;clock.Stop();ShowTime();if(!Built)remaining.Text="";AllowDrop=browse.IsEnabled=true;
            foreach(var b in cards)b.IsEnabled=true;
            Choose(mode);
            if(!Built)elapsed.Text="Elapsed:  "+Duration(Math.Floor(clock.Elapsed.TotalSeconds));
        }
        if(Built&&dialog==null)Finish();
    }
}
}



