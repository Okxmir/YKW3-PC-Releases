using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;
static class BanqueLocale {
 [STAThread] static void Main(string[] args){
  var here = AppDomain.CurrentDomain.BaseDirectory;
  using(var single=new Mutex(false,@"Local\YKW3GuichetLocalFR1")){
   try{
    if(!single.WaitOne(0))return;
    string rom=Path.GetFullPath(Path.Combine(here,@"..\..\..\Yo-Kai Watch 3 (France).3ds"));
    string data=Path.Combine(here,"Profil");
    if(!File.Exists(rom)||!File.Exists(Path.Combine(data,@"games\00040000001d6900\save\game1.yw")))
        throw new Exception("The French game or the test backup is absent.");
    var app=new ProcessStartInfo(Path.Combine(here,"Banque.exe"),"--play \""+rom+"\"");
    app.WorkingDirectory=here;app.UseShellExecute=false;
    app.EnvironmentVariables.Remove("YW2_CONTROL");
    app.EnvironmentVariables["YKW3_TEST_DATA"]=data;
    app.EnvironmentVariables["YKW3_BANQUE_FR"]="1";
    app.EnvironmentVariables["YKW3_PACKS"]=@"D:\YoKaiWatch3-1080p\Test-HUD-HD\Assets";
    if(args.Length==1 && args[0]=="--check" && File.Exists(Path.Combine(here,"cmd")))
        app.EnvironmentVariables["YW2_CONTROL"]=here;
    app.RedirectStandardError=true;
    using(var p=Process.Start(app))
    using(var o=new StreamWriter(Path.Combine(here,"Dernier-test.log"),false)){
        o.AutoFlush=true;
        string line;while((line=p.StandardError.ReadLine())!=null)o.WriteLine(line);
        p.WaitForExit();
        if(p.ExitCode!=0)throw new Exception("Close the test. See Last-test.log in this folder.");
    }
   }catch(Exception e){MessageBox.Show(e.Message,"Guichet cadeaux • Test local");}
  }
 }
}

