using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.Platform.Storage;
using Avalonia.Themes.Fluent;
using Avalonia.Threading;
using Avalonia.Input;
using System.Diagnostics;
using System.Runtime.Versioning;
[assembly:SupportedOSPlatform("linux")]

sealed class App : Application {
    internal static string Preview,Restart;
    static int Main(string[] args){
        try {
            if(args is ["--pad-icons",var input,var offset,var target]){
                PadArt.Build(input,long.Parse(offset),target);return 0;
            }
            if(args is ["--self-test"])return Tests.Run();
            if(args is ["--preview",var preview])Preview=preview;
            Directory.CreateDirectory(Kit.store);
            using var guard=new FileStream(Kit.Data("Setup.lock"),FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None);
            if(args is ["--build",var file]){
                Kit.Prepare(file,(n,s)=>Console.WriteLine($"{n} {s}"));return 0;
            }
            int code=AppBuilder.Configure<App>().UsePlatformDetect().WithInterFont()
                .StartWithClassicDesktopLifetime(args);
            if(Restart!=null){
                guard.Dispose();
                var start=Kit.Command(Kit.home,Restart,"--appimage-extract-and-run");
                foreach(var k in new[]{"APPIMAGE","APPDIR","ARGV0","OWD"})start.Environment.Remove(k);
                Process.Start(start);
            }
            return code;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
    public override void Initialize(){
        RequestedThemeVariant=Avalonia.Styling.ThemeVariant.Light;
        Styles.Add(new FluentTheme());
    }
    public override void OnFrameworkInitializationCompleted(){
        if(ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
            desktop.MainWindow=new Launcher();
        base.OnFrameworkInitializationCompleted();
    }
}

sealed class Launcher : Window {
    const string Ink="#182d50",Blue="#1c487d",Paper="#fffbf2",Sub="#536985",Gold="#ffdc2b";
    static IBrush Brush(string color)=>SolidColorBrush.Parse(color);
    static TextBlock Text(string text,double size=16,string color=Ink,bool bold=false)=>new(){
        Text=text,FontSize=size,Foreground=Brush(color),FontWeight=bold?FontWeight.Bold:FontWeight.Normal,
        VerticalAlignment=VerticalAlignment.Center,TextWrapping=TextWrapping.Wrap};
    static Button Btn(string label,Action click,string color="#e8f0fa",string ink=Ink){
        var b=new Button{Content=label,FontWeight=FontWeight.SemiBold,FontSize=15,
            Background=Brush(color),Foreground=Brush(ink),CornerRadius=new(11),Padding=new(14,9),
            HorizontalContentAlignment=HorizontalAlignment.Center,VerticalContentAlignment=VerticalAlignment.Center};
        b.Click+=(_,_)=>click();
        return b;
    }
    static void Place(Canvas canvas,Control c,int x,int y,int w,int h){
        Canvas.SetLeft(c,x);Canvas.SetTop(c,y);c.Width=w;c.Height=h;canvas.Children.Add(c);
    }
    readonly Canvas layout=new(){Width=1040,Height=620,Background=Brush(Paper)};
    readonly Canvas hero=new(){Background=Brush(Ink),ClipToBounds=true};
    readonly StackPanel menu=new(){Orientation=Orientation.Horizontal,Spacing=6};
    readonly StackPanel page=new(){Spacing=4};
    readonly TextBlock status=Text("",13,Sub);
    readonly ProgressBar progress=new(){Minimum=0,Maximum=100,IsVisible=false};
    readonly Button play;
    readonly string[] tabs=["Game","Display","Controls","Audio","Files"];
    readonly ScrollViewer viewport;
    Dictionary<string,string> cfg=Kit.Settings();
    int tab;
    bool busy;
    bool ctrl;
    string rom=Kit.Last;
    int Edition(){try{return Kit.Detect(rom);}catch{return -1;}}
    public Launcher(){
        Title="Yo-kai Watch 3   •   Linux Launcher   •   v"+Updates.Current;
        Width=1040;Height=620;MinWidth=720;MinHeight=430;
        Background=Brush(Paper);WindowStartupLocation=WindowStartupLocation.CenterScreen;
        Content=new Viewbox{Child=layout,Stretch=Stretch.Uniform};
        Place(layout,hero,0,0,412,620);
        play=Btn("▶  Play",()=>_=Launch(true,ctrl),Gold,Ink);
        play.FontSize=28;play.FontWeight=FontWeight.Bold;play.CornerRadius=new(36);
        play.BorderThickness=new(3);play.BorderBrush=Brush("#ffffff");
        AddHandler(KeyDownEvent,(_,e)=>ctrl=e.KeyModifiers.HasFlag(KeyModifiers.Control),Avalonia.Interactivity.RoutingStrategies.Tunnel);
        AddHandler(KeyUpEvent,(_,e)=>ctrl=e.KeyModifiers.HasFlag(KeyModifiers.Control),Avalonia.Interactivity.RoutingStrategies.Tunnel);
        Deactivated+=(_,_)=>ctrl=false;
        play.AddHandler(PointerPressedEvent,(_,e)=>ctrl=e.KeyModifiers.HasFlag(KeyModifiers.Control),Avalonia.Interactivity.RoutingStrategies.Tunnel);
        Place(layout,play,54,478,304,68);
        Place(layout,menu,437,15,590,52);
        Place(layout,new Border{Background=Brush("#d6dde7")},412,82,628,1);
        viewport=new(){Content=page};
        Place(layout,viewport,444,97,580,435);
        page.Margin=new(0,0,16,0);
        Place(layout,progress,444,534,564,5);
        Place(layout,new Border{Background=Brush("#d6dde7")},412,546,628,1);
        Place(layout,Btn("Defaults",()=>{cfg=new(Kit.Defaults);ShowTab(tab);}),444,561,120,43);
        status.TextAlignment=TextAlignment.Center;
        Place(layout,status,570,548,275,70);
        Place(layout,Btn("Save",()=>{try{Kit.Save(cfg);status.Text="Settings saved";}catch(Exception e){Error(e);}},Blue,"White"),850,561,158,43);
        DrawArt();ShowTab(0);
        Closing+=(_,e)=>{if(busy){e.Cancel=true;status.Text="Please let the current task finish."; }};
        Opened+=async (_,_)=>{
            if(App.Preview!=null){
                Directory.CreateDirectory(App.Preview);
                foreach(var i in new[]{0,1,2,3,4}){
                    ShowTab(i);await Task.Delay(350);
                    using var bmp=new RenderTargetBitmap(new PixelSize(1040,620));
                    bmp.Render(layout);bmp.Save(Path.Combine(App.Preview,tabs[i]+".png"));
                }
                Close();
            }else if(!File.Exists(Kit.Data("NoAutoUpdate")))await Update();
        };
    }
    void Brand(Canvas c){
        c.Background=new LinearGradientBrush{StartPoint=new RelativePoint(0,0,RelativeUnit.Relative),EndPoint=new RelativePoint(0.7,1,RelativeUnit.Relative),GradientStops={new GradientStop(Color.Parse("#103667"),0),new GradientStop(Color.Parse("#171D44"),1)}};
        for(int row=0;row<20;row++)for(int col=0;col<14;col++){
            int w=(int)Math.Max(2,8-row*.3);
            Place(c,new Avalonia.Controls.Shapes.Ellipse{Fill=Brush("#1737A9FD")},col*32+(row%2)*16,row*29,w,w);
        }
        var mark=Text("YO-KAI WATCH",36,"#FFFFFF",true);
        mark.FontWeight=FontWeight.Black;mark.FontStyle=FontStyle.Italic;
        Place(c,mark,37,31,307,62);
        var three=Text("3",60,"#FFDA31",true);three.FontWeight=FontWeight.Black;three.FontStyle=FontStyle.Italic;
        Place(c,three,329,15,56,89);
        mark.TextWrapping=TextWrapping.NoWrap;var tag=Text("L I N U X    /    x 8 6 - 6 4",14,"#7FE9F3",true);tag.TextAlignment=TextAlignment.Center;
        Place(c,tag,0,91,412,24);
        var dial=new Canvas{Width=412,Height=320};
        Place(c,dial,0,129,412,320);
        Action<int,string,string,int> circle=(r,fill,line,width)=>Place(dial,new Avalonia.Controls.Shapes.Ellipse{Fill=Brush(fill),Stroke=Brush(line),StrokeThickness=width},206-r,160-r,2*r,2*r);
        circle(191,"#00000000","#283C85D3",1);circle(166,"#00000000","#32479ED8",1);
        circle(134,"#101D44","#0B1835",6);circle(124,"#165288","#A6F5FF",6);
        for(int i=0;i<48;i++){
            var tick=new Avalonia.Controls.Shapes.Rectangle{Fill=Brush(i%4==0?"#FBFEFF":"#80C8E6"),RadiusX=2,RadiusY=2};
            Place(dial,tick,204,44,4,i%4==0?13:6);
            tick.RenderTransform=new RotateTransform(i*7.5);tick.RenderTransformOrigin=new RelativePoint(2,116,RelativeUnit.Absolute);
        }
        circle(99,"#12244D","#3495D6",3);
        string[] colors={"#FF6862","#FF9640","#FFDF42","#AEE865","#37E2BB","#27D3F8","#53A3FF","#8E86FF","#F286D2","#FF697C"};
        for(int i=0;i<10;i++){
            var wedge=new Avalonia.Controls.Shapes.Path{Fill=Brush(colors[i]),Data=Geometry.Parse("M 181,74 A 90,90 0 0 1 231,74 L 222,105 A 57,57 0 0 0 190,105 Z"),RenderTransform=new RotateTransform(36*i),RenderTransformOrigin=new RelativePoint(206,160,RelativeUnit.Absolute)};
            dial.Children.Add(wedge);
        }
        for(int i=0;i<4;i++){
            var star=new Avalonia.Controls.Shapes.Path{Fill=Brush(i%2==0?"#FFDB3A":"#8CF5FF"),Data=Geometry.Parse("M 0,17 Q 15,15 17,0 Q 19,15 34,17 Q 19,19 17,34 Q 15,19 0,17")};
            Place(dial,star,new[]{46,325,342,36}[i],new[]{33,218,49,195}[i],34,34);
        }
        var hand=new Avalonia.Controls.Shapes.Path{Fill=Brush("#FFFFFF"),Stroke=Brush(Ink),StrokeThickness=3,Data=Geometry.Parse("M 152,206 L 197,151 L 283,85 L 215,169 Z")};
        dial.Children.Add(hand);circle(19,"#FFCE29","#0F173B",4);circle(8,"#FFFFFF","#FF8D00",2);
    }
    void DrawArt(){
        hero.Children.Clear();
        int n=Edition();
        void Center(string s,int y,int h,int size,string color="White"){
            var label=Text(s,size,color,true);label.TextAlignment=TextAlignment.Center;
            Place(hero,label,12,y,388,h);
        }
        var dir=Kit.Data("Artwork/"+(n<0?"":Kit.ids[n]));
        Avalonia.Media.Imaging.Bitmap logo=null;bool art=false;
        try{
            if(n<0)throw new FileNotFoundException();
            Image Pic(string file)=>new(){Source=new Avalonia.Media.Imaging.Bitmap(Path.Combine(dir,file)),Stretch=Stretch.UniformToFill};
            logo=new Avalonia.Media.Imaging.Bitmap(Path.Combine(dir,"Title.png"));
            Place(hero,Pic("Town.jpg"),0,0,412,265);
            var group=Pic("Friends.png");
            group.Source=new CroppedBitmap((Avalonia.Media.Imaging.Bitmap)group.Source,new PixelRect(0,0,1600,956));
            group.Clip=Geometry.Parse("M0,40 L448,4 L448,268 L0,268 Z");
            Place(hero,group,-18,190,448,268);
            art=true;
        }catch{
            hero.Children.Clear();
            Brand(hero);
        }
        foreach(var pair in new[]{(205,Ink,8),(207,Gold,4),(445,Gold,4)}){
            if(pair.Item1<400 && !art)continue;
            Place(hero,new Border{Background=Brush(pair.Item2),RenderTransform=new RotateTransform(pair.Item1>400?-3:-4.59)},-20,pair.Item1,454,pair.Item3);
        }
        Place(hero,new Border{Background=Brush(Ink),RenderTransform=new RotateTransform(-3)},-20,450,454,194);
        for(int j=0;j<14;j++)for(int i=0;i<27;i++)
            Place(hero,new Avalonia.Controls.Shapes.Ellipse{Fill=Brush("#153F86DF")},i*16+(j%2)*8,462+j*15,6,6);
        if(art)Place(hero,new Image{Source=logo,Stretch=Stretch.Uniform},18,11,376,206);
        Center(n<0?"European edition  /  4 GiB":Kit.labels[n]+"   ·   "+Kit.codes[n]+"   ·   Full HD",548,37,15);
        Center("Low FPS? Hold Ctrl and click Play",581,25,13,"#b6d2f8");
        play.Content=n<0?"Choose cartridge":"▶  Play";
    }
    void Row(string title,Control control,string hint=null){
        var g=new Grid{ColumnDefinitions=new("*,Auto"),MinHeight=40,ColumnSpacing=12};
        var labels=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        labels.Children.Add(Text(title,16,Ink,true));
        if(hint!=null)labels.Children.Add(Text(hint,13,Sub));
        g.Children.Add(labels);Grid.SetColumn(control,1);control.VerticalAlignment=VerticalAlignment.Center;g.Children.Add(control);
        page.Children.Add(g);
    }
    void Toggle(string title,string key,string hint=null){
        var t=new ToggleSwitch{OnContent="",OffContent="",IsChecked=cfg.GetValueOrDefault(key)=="1",MinWidth=48};
        t.IsCheckedChanged+=(_,_)=>cfg[key]=t.IsChecked==true?"1":"0";Row(title,t,hint);
    }
    void Banner(string title,string note){
        var lines=new StackPanel{Spacing=3};
        lines.Children.Add(Text(title,20,"White",true));lines.Children.Add(Text(note,14,"#d1e9ff"));
        page.Children.Add(new Border{Child=lines,Background=Brush(Blue),CornerRadius=new(14),Padding=new(18,11)});
    }
    void ShowTab(int index){
        tab=index;menu.Children.Clear();page.Children.Clear();viewport.Offset=default;
        for(int i=0;i<tabs.Length;i++){
            int t=i;
            var b=Btn(tabs[i],()=>ShowTab(t),i==tab?"#dfedfb":Paper,i==tab?Blue:Ink);
            b.Width=111;b.Height=51;menu.Children.Add(b);
        }
        int n=Edition();
        switch(index){
            case 0:
                Banner(n<0?"Build from your cartridge":Kit.labels[n]+"   ·   "+Kit.codes[n],n<0?"European edition   ·   4 GiB   ·   .3ds":"Linux x86-64   ·   "+Path.GetFileName(rom));
                Row("Game cartridge",Btn("Browse",()=>_=Pick()),"English, French, German, Italian or Spanish");
                Row("Native game module",Btn("Build",()=>_=Launch(false,false)),n>=0&&Kit.IsElf(Kit.Module(n))?"Installed":"Build once before playing");
                Row("HD textures",Btn("Build HD",()=>_=Launch(false,false,1)),"Build locally from this cartridge");
                Row("HD textures and movies",Btn("Build all",()=>_=Launch(false,false,2)),"Requires extra storage and Python 3.12+");
                Row("Online",Text(Online.ProfileStatus,14,Sub),"Uses the launcher’s configured multiplayer service");
                break;
            case 1:
                Banner("Full HD     ·     16 ∶ 9","1920 × 1080 pixels");
                var choice=new StackPanel{Orientation=Orientation.Horizontal,Spacing=6};
                foreach(bool single in new[]{true,false}){
                    var selected=(cfg["single_screen"]=="1")==single;
                    var button=Btn(single?"Single":"Dual",()=>{
                        cfg["fusion"]=cfg["single_screen"]=single?"1":"0";ShowTab(1);
                    },selected?Ink:"#e8f0fa",selected?"White":Ink);
                    button.Width=130;choice.Children.Add(button);
                }
                Row("Screen layout",choice);
                Toggle("Fullscreen","fullscreen","Press F11 to toggle windowed mode.");
                Toggle("Widescreen","widescreen");Toggle("Smooth edges","smooth_edges");
                Toggle("HD textures","hd_textures");Toggle("HD movies","hd_movies");
                Toggle("60 FPS interpolation","frame_interpolation");Toggle("Vertical sync","vsync");break;
            case 2:
                Banner("Controls","Keyboard and controller buttons. The left stick moves the circle pad.");
                string[] buttons=["east","south","north","west","leftshoulder","rightshoulder","lefttrigger","righttrigger","start","back","dpup","dpdown","dpleft","dpright","leftstick","rightstick",""];
                string[] names=["East (A)","South (B)","North (X)","West (Y)","L","R","ZL","ZR","Start","Select","D-pad up","D-pad down","D-pad left","D-pad right","Left stick","Right stick","Unbound"];
                int action=0;
                foreach(var binding in "a:K b:J x:I y:U l:Q r:E zl:1 zr:3 start:Return select:Backspace up:Up down:Down left:Left right:Right circle_up:W circle_down:S circle_left:A circle_right:D".Split(' ')){
                    var pair=binding.Split(':');string name="key_"+pair[0];
                    var key=new TextBox{Text=cfg.GetValueOrDefault(name,pair[1]),Width=180};
                    key.TextChanged+=(_,_)=>cfg[name]=key.Text.Trim();
                    var inputs=new StackPanel{Orientation=Orientation.Horizontal,Spacing=8};
                    inputs.Children.Add(key);
                    if(action<14){
                        var pad="pad_"+pair[0];var value=cfg.GetValueOrDefault(pad,buttons[action]);
                        int i=Array.IndexOf(buttons,value);
                        if(i<0)i=Array.IndexOf(new[]{"b","a","y","x"},value);
                        var pick=new ComboBox{ItemsSource=names,SelectedIndex=i,Width=155};
                        pick.SelectionChanged+=(_,_)=>{if(pick.SelectedIndex>=0)cfg[pad]=buttons[pick.SelectedIndex];};
                        inputs.Children.Add(pick);
                    }
                    ++action;
                    Row(pair[0].Replace('_',' ').ToUpperInvariant(),inputs);
                }break;
            case 3:
                Banner("Audio","Game sound and playback");
                var slider=new Slider{Minimum=0,Maximum=100,Width=260,Value=int.TryParse(cfg["volume"],out int vol)?vol:100};
                slider.ValueChanged+=(_,_)=>cfg["volume"]=Math.Round(slider.Value).ToString();
                Row("Master volume",slider);Toggle("Mute in background","mute_in_background");Toggle("Mono audio","mono");break;
            case 4:
                Banner("Files and updates","Linux   ·   v"+Updates.Current);
                Row("Player data",Btn("Open folder",()=>Open(Kit.store)),Kit.store);
                Row("HD packs",Btn("Open folder",()=>Open(Kit.AssetPath)),Kit.AssetPath);
                Row("Game logs",Btn("Open folder",()=>Open(Kit.Data("Logs"))));
                var auto=new ToggleSwitch{OnContent="",OffContent="",IsChecked=!File.Exists(Kit.Data("NoAutoUpdate"))};
                auto.IsCheckedChanged+=(_,_)=>{try{if(auto.IsChecked==true)File.Delete(Kit.Data("NoAutoUpdate"));else Kit.Atomic(Kit.Data("NoAutoUpdate"),"1");}catch(Exception e){Error(e);}};
                Row("Automatic updates",auto,"Check for signed Linux builds on startup");
                Row("Linux AppImage",Btn("Check now",()=>_=Update()));break;
        }
    }
    void Open(string path){try{Directory.CreateDirectory(path);Process.Start(Kit.Command(Kit.home,"xdg-open",path));}catch(Exception e){Error(e);}}
    async Task Pick(){
        try{
            var files=await StorageProvider.OpenFilePickerAsync(new(){Title="Select your European cartridge",AllowMultiple=false,FileTypeFilter=[new("3DS cartridge"){Patterns=["*.3ds","*.3DS"]}]});
            if(files.FirstOrDefault()?.TryGetLocalPath() is string path){
                Kit.Detect(path);rom=path;DrawArt();ShowTab(0);status.Text="Cartridge selected";
            }
        }catch(Exception e){Error(e);}
    }
    void Error(Exception e){
        var message=e.GetBaseException().Message;
        status.Text=message.Length>110?message[..107]+"…":message;
        ToolTip.SetTip(status,message);Console.Error.WriteLine(e);
    }
    void Lock(bool value){
        busy=value;foreach(var c in layout.Children)if(c!=status && c!=progress)c.IsEnabled=!value;
    }
    async Task Update(){
        if(busy)return;
        Lock(true);
        try{
            status.Text=await Updates.Check(s=>status.Text=s);
            if(Updates.Installed){
                App.Restart=Environment.GetEnvironmentVariable("APPIMAGE");
                Lock(false);Close();
            }
        }catch(Exception e){status.Text="Update unavailable · offline";Console.Error.WriteLine(e.Message);}
        finally{Lock(false);}
    }
    async Task Launch(bool run,bool safe,int hd=0){
        if(busy)return;
        if(Edition()<0){await Pick();if(Edition()<0)return;}
        Lock(true);progress.IsVisible=true;progress.Value=0;
        void Report(int n,string s)=>Dispatcher.UIThread.Post(()=>{progress.Value=n;status.Text=s;});
        try{
            Kit.Save(cfg);
            await Task.Run(()=>{
                int n=Kit.Prepare(rom,Report);
                if(hd!=0)Hd.Build(rom,n,hd==2,Report);
                if(run)Kit.Play(rom,n,safe,Report);
            });
            cfg=Kit.Settings();
            if(hd!=0){cfg["hd_textures"]="1";if(hd==2)cfg["hd_movies"]="1";Kit.Save(cfg);}
            DrawArt();ShowTab(tab);status.Text="Ready";
        }catch(Exception e){Error(e);}
        finally{Lock(false);progress.IsVisible=false;}
    }
}
