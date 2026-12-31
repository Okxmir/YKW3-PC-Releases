using System;
using System.IO;
using System.IO.Pipes;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Security.Principal;

// Owned by Launcher for the lifetime of Engine.exe only. No account login,
// tokens, network requests or game file changes are needed for local RPC.
internal sealed class DiscordPresence : IDisposable {
    internal const string AppId = "";
    internal const string ImageKey = "ykw3";
    readonly int pid, language;
    readonly long started = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
    readonly string logs;
    readonly ManualResetEvent stop = new ManualResetEvent(false);
    readonly Thread worker;
    readonly JavaScriptSerializer json = new JavaScriptSerializer {MaxJsonLength=65536, RecursionLimit=32};
    string journal;
    long offset;
    int mode;
    static readonly string[][] states = {
        new[]{"In game","En jeu","Im Spiel","In gioco","En partida"},
        new[]{"Exploring","Exploration","Auf Erkundung","In esplorazione","Explorando"},
        new[]{"In battle","En combat","Im Kampf","In battaglia","En combate"},
        new[]{"Yo-kai Pad","Yo-kai Pad","Yo-kai Pad","Yo-kai Pad","Yo-kai Pad"},
        new[]{"Blasters T","Blasters T","Blasters T","Blasters T","Blasters T"},
        new[]{"Title screen","Écran titre","Titelbildschirm","Schermata del titolo","Pantalla de título"},
        new[]{"Battle results","Résultats du combat","Kampfergebnis","Risultati della battaglia","Resultados del combate"}
    };
    internal static bool Enabled(string store) {
        try {
            string path=Path.Combine(store,"DiscordPresence.txt");
            return !File.Exists(path) || File.ReadAllText(path).Trim()=="1";
        } catch { return false; }
    }
    internal static DiscordPresence Start(string store,int pid,int language) {
        try {
            if(!Enabled(store) || AppId.Length<17) return null;
            var instance=new DiscordPresence(store,pid,language);
            instance.worker.Start();
            return instance;
        } catch { return null; } // Discord is optional, even on a broken installation.
    }
    internal DiscordPresence(string store,int pid,int language) {
        this.pid=pid;
        this.language=language;
        logs=Path.Combine(store,"Logs");
        worker=new Thread(Run){Name="Discord Rich Presence",IsBackground=true};
    }
    internal void RequestStop() { stop.Set(); }
    public void Dispose() {
        RequestStop();
        if(worker.IsAlive && !worker.Join(400))return;
        stop.Dispose();
    }
    static int Mode(string value) {
        if(value.StartsWith("blasters_",StringComparison.Ordinal))return 4;
        if(value.EndsWith("_combat",StringComparison.Ordinal))return 2;
        switch(value) {
            case "titre": return 5;
            case "exploration": case "carte": case "guide_carte": return 1;
            case "attaque": case "combat": case "charge": case "ciblage": case "placement":return 2;
            case "applications": case "applications_equipe": case "inventaire_equipement":
            case "journal": case "medailles": return 3;
            case "victoire": case "recompenses": case "transition_resultats": return 6;
            default:return 0;
        }
    }
    // Only read new complete lines from this play session. Nothing from a log
    // is copied to Discord: every displayed string comes from the table above.
    internal string Status() {
        try {
            if(journal==null) {
                long first=long.MaxValue;
                foreach(var file in Directory.EnumerateFiles(logs,"session-*.log")){
                    var name=Path.GetFileNameWithoutExtension(file);
                    long stamp;
                    if(name.Length>8 && long.TryParse(name.Substring(8),out stamp) &&
                       stamp>=started-1000 && stamp<first && stamp<=started+30000){
                        first=stamp;journal=file;
                    }
                }
            }
            if(journal!=null)using(var f=new FileStream(journal,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete)){
                long length=f.Length;
                if(offset>length)offset=0;
                if(length>offset){
                    offset=Math.Max(offset,length-32768);
                    f.Position=offset;
                    byte[] data=new byte[(int)(length-offset)];
                    int n=f.Read(data,0,data.Length);
                    int end=n==0?-1:Array.LastIndexOf(data,(byte)10,n-1);
                    if(end>=0){
                        offset+=end+1;
                        foreach(var line in Encoding.UTF8.GetString(data,0,end).Split('\n')){
                            const string prefix="interface: ";
                            if(!line.StartsWith(prefix,StringComparison.Ordinal))continue;
                            int space=line.IndexOf(' ',prefix.Length);
                            if(space>prefix.Length)mode=Mode(line.Substring(prefix.Length,space-prefix.Length));
                        }
                    }
                }
            }
        } catch(IOException){} catch(UnauthorizedAccessException){}
        return states[mode][language];
    }
    void Run(){
        while(!stop.WaitOne(0)){
            for(int index=0;index<10 && !stop.WaitOne(0);index++){
                try {
                    using(var pipe=new NamedPipeClientStream(".","discord-ipc-"+index,PipeDirection.InOut,
                              PipeOptions.Asynchronous,TokenImpersonationLevel.Identification)){
                        pipe.Connect(40);
                        Session(pipe,AppId);
                    }
                    break;
                } catch(TimeoutException){} catch(Exception){}
            }
            if(stop.WaitOne(10000))return;
        }
    }
    static void Send(Stream pipe,int opcode,byte[] body) {
        var frame=new byte[8+body.Length];
        BitConverter.GetBytes(opcode).CopyTo(frame,0);
        BitConverter.GetBytes(body.Length).CopyTo(frame,4);
        body.CopyTo(frame,8);
        if(!pipe.WriteAsync(frame,0,frame.Length).Wait(200))throw new IOException("Discord IPC write timeout");
    }
    static async Task<byte[]> Read(Stream pipe,int count){
        var bytes=new byte[count];
        for(int p=0;p<count;){
            int n=await pipe.ReadAsync(bytes,p,count-p).ConfigureAwait(false);
            if(n<=0)throw new EndOfStreamException();
            p+=n;
        }
        return bytes;
    }
    static async Task<Tuple<int,byte[]>> Receive(Stream pipe) {
        var header=await Read(pipe,8).ConfigureAwait(false);
        int size=BitConverter.ToInt32(header,4);
        if(size<0 || size>65536)throw new InvalidDataException();
        return Tuple.Create(BitConverter.ToInt32(header,0),await Read(pipe,size).ConfigureAwait(false));
    }
    byte[] Encode(object value){return Encoding.UTF8.GetBytes(json.Serialize(value));}
    void Publish(Stream pipe,string state){
        var activity=state==null ? null : new {
            type=0, details="By Okami", state=state,
            timestamps=new {start=started/1000},
            assets=new {large_image=ImageKey,large_text="Yo-kai Watch 3 PC Port"}
        };
        Send(pipe,1,Encode(new {cmd="SET_ACTIVITY",args=new {pid=pid,activity=activity},nonce=Guid.NewGuid().ToString("N")}));
    }
    internal void Session(Stream pipe,string id){
        Send(pipe,0,Encode(new {v=1,client_id=id}));
        bool ready=false;
        var clock=System.Diagnostics.Stopwatch.StartNew();
        long next=0;
        string previous=null;
        Task<Tuple<int,byte[]>> read=Receive(pipe);
        var waits=new[]{stop,((IAsyncResult)read).AsyncWaitHandle};
        while(!stop.WaitOne(0)){
            if(!ready && clock.ElapsedMilliseconds>5000)return;
            if(ready && clock.ElapsedMilliseconds>=next){
                string state=Status();
                if(previous!=state){Publish(pipe,state);previous=state;next=clock.ElapsedMilliseconds+5000;}
                else next=clock.ElapsedMilliseconds+1500;
            }
            if(WaitHandle.WaitAny(waits,500)!=1)continue;
            waits[1].Dispose();
            var frame=read.GetAwaiter().GetResult();
            if(frame.Item1==2)return;
            if(frame.Item1==3)Send(pipe,4,frame.Item2);
            if(frame.Item1==1){
                var reply=json.Deserialize<Dictionary<string,object>>(Encoding.UTF8.GetString(frame.Item2));
                object evt;
                if(reply!=null && reply.TryGetValue("evt",out evt)){
                    if((string)evt=="ERROR")return;
                    if((string)evt=="READY")ready=true;
                }
            }
            read=Receive(pipe);
            waits[1]=((IAsyncResult)read).AsyncWaitHandle;
        }
        if(previous!=null)Publish(pipe,null);
    }
}
