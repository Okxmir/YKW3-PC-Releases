using System;
using System.IO;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.IO.Pipes;
using System.Web.Script.Serialization;
using System.Collections.Generic;

static class TestPresence {
    static void Check(bool ok,string msg){if(!ok)throw new Exception(msg);}
    static void Frame(Stream s,int opcode,string body){
        var b=Encoding.UTF8.GetBytes(body);
        var w=new BinaryWriter(s);
        w.Write(opcode);w.Write(b.Length);w.Write(b);w.Flush();
    }
    static string Read(Stream s,int op){
        var r=new BinaryReader(s);
        Check(r.ReadInt32()==op,"opcode");
        return Encoding.UTF8.GetString(r.ReadBytes(r.ReadInt32()));
    }
    static Dictionary<string,object> Parse(string s){
        return new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(s);
    }
    static void Main(string[] args){
        var dir=args[0];
        var logs=Path.Combine(dir,"Logs");
        Directory.CreateDirectory(logs);
        var path=Path.Combine(dir,"DiscordPresence.txt");
        Check(DiscordPresence.Enabled(dir),"default");
        File.WriteAllText(path,"0\n");
        Check(!DiscordPresence.Enabled(dir) && DiscordPresence.Start(dir,12,0)==null,"privacy switch");
        File.WriteAllText(path,"1\n");
        File.WriteAllText(Path.Combine(logs,"session-1600000000000.log"),"interface: combat (1 actions)\n");
        var p=new DiscordPresence(dir,1234567,1);
        Check(p.Status()=="En jeu","stale session");
        var log=Path.Combine(logs,"session-"+DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()+".log");
        File.WriteAllText(log,"interface: exploration (2 actions)\ninterface: combat ");
        Check(p.Status()=="Exploration","partial line");
        File.AppendAllText(log,"(6 actions)\n");
        var names=new[]{"In battle","En combat","Im Kampf","In battaglia","En combate"};
        for(int i=0;i<5;i++)using(var local=new DiscordPresence(dir,1,i))
            Check(local.Status()==names[i],"language "+i);
        var endpoint="YkwTest-"+Guid.NewGuid().ToString("N");
        using(var server=new NamedPipeServerStream(endpoint,PipeDirection.InOut,1,PipeTransmissionMode.Byte,PipeOptions.Asynchronous))
        using(var client=new NamedPipeClientStream(".",endpoint,PipeDirection.InOut,PipeOptions.Asynchronous)){
            client.Connect(500);server.WaitForConnection();
            var job=Task.Run(()=>p.Session(client,"local-protocol-test"));
            Check((string)Parse(Read(server,0))["client_id"]=="local-protocol-test","handshake");
            Frame(server,1,"{\"evt\":\"READY\"}");
            var set=Parse(Read(server,1));
            Check((string)set["cmd"]=="SET_ACTIVITY","command");
            var arg=(Dictionary<string,object>)set["args"];
            Check((int)arg["pid"]==1234567,"game pid");
            var activity=(Dictionary<string,object>)arg["activity"];
            Check((string)activity["state"]=="En combat" && (string)activity["details"]=="By Okami","credit");
            Check((string)((Dictionary<string,object>)activity["assets"])["large_image"]==DiscordPresence.ImageKey,"icon");
            var start=((Dictionary<string,object>)activity["timestamps"])["start"].ToString();
            Frame(server,3,"heartbeat");
            Check(Read(server,4)=="heartbeat","ping/pong");
            File.AppendAllText(log,"interface: blasters_raid (5 actions)\nprivate log data\n");
            var change=Read(server,1);
            Check(change.Contains("Blasters T") && change.Contains(start) && !change.Contains("private"),"dynamic mode");
            // Trigger end of the game while a read is pending.
            p.RequestStop();
            Check(Read(server,1).Contains("\"activity\":null"),"clear activity");
            Check(job.Wait(1000),"stop");
        }
        p.Dispose();
        Console.WriteLine("Passed: privacy, session filtering, 5 languages, partial lines, handshake, engine PID, credit, icon, updates, elapsed time, PING and shutdown.");
    }
}
