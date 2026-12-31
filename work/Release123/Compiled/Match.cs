using System.Net;
using System.Net.Sockets;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.MemoryMappedFiles;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Security.Cryptography;

internal sealed class Match : IDisposable {
    readonly MemoryMappedFile file;
    readonly MemoryMappedViewAccessor view;
    readonly CancellationTokenSource stop=new CancellationTokenSource();
    readonly Task loop;
    internal static string Runtime(){
        // A launcher copied by itself may be next to a pre-online engine.
        // Prefer the installed engine when it matches this build or a newer
        // signed engine-only update. Never overwrite another installation.
        string path=Path.Combine(Kit.root,"Engine.exe");
        using(var src=typeof(Match).Assembly.GetManifestResourceStream("PC.Game")){
            string digest;
            using(var h=SHA256.Create())digest=BitConverter.ToString(h.ComputeHash(src)).Replace("-","").ToLowerInvariant();
            if(File.Exists(path)){
                string actual=Kit.Hash(path);
                if(actual==digest)return path;
                string manifest=Path.Combine(Kit.root,"Update.txt");
                if(File.Exists(manifest)){
                    var release=new Updater.Release(File.ReadAllBytes(manifest));
                    if(release.Version>new Version(1,0,14) && release.Files["Engine.exe"]==actual)return path;
                }
            }
            string bundled=Path.Combine(Kit.root,"Game."+digest.Substring(0,16)+".exe");
            if(!File.Exists(bundled)){
                src.Position=0;
                string temp=bundled+"."+Guid.NewGuid().ToString("N")+".pending";
                using(var dst=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None))src.CopyTo(dst);
                if(Kit.Hash(temp)!=digest)throw new IOException("Game runtime extraction failed.");
                File.Move(temp,bundled);
            }
            if(Kit.Hash(bundled)!=digest)throw new IOException("Game runtime file mismatch.");
            return bundled;
        }
    }
    readonly UdpClient local=new UdpClient(new IPEndPoint(IPAddress.Loopback,0));
    readonly object gate=new object();
    readonly long id=BitConverter.ToInt64(Guid.NewGuid().ToByteArray(),0);
    readonly Stopwatch clock=Stopwatch.StartNew();
    readonly Queue<byte[]> queue=new Queue<byte[]>();
    readonly Dictionary<long,Peer> peers=new Dictionary<long,Peer>();
    sealed class Peer { public long last,seq; }
    IPEndPoint engine;
    long hello=-9000,sequence,pong;
    int mode;
    bool connected;
    ulong own,network;
    long hostId,hostGeneration,generation=1,lastHost;
    bool hosting;
    readonly Task pump;

    public static Match Create(ProcessStartInfo start, int edition) {
        if (string.IsNullOrWhiteSpace(Project.Host) || string.IsNullOrWhiteSpace(Project.Key)
                || string.IsNullOrWhiteSpace(PublicGroup.Seed)) {
            start.EnvironmentVariables.Remove("YKW3_SUPABASE");
            start.EnvironmentVariables.Remove("YKW3_ONLINE_CHANNEL");
            return null;
        }
        return new Match(start, edition);
    }

    public Match(ProcessStartInfo start,int edition){
        string token="YKW3-"+Guid.NewGuid().ToString("N");
        file=MemoryMappedFile.CreateNew(token,64);
        view=file.CreateViewAccessor();
        local.Client.IOControl(unchecked((int)0x9800000C),new byte[4],null);
        view.Write(16,((IPEndPoint)local.Client.LocalEndPoint).Port);
        start.EnvironmentVariables["YKW3_SUPABASE"]="1";
        start.EnvironmentVariables["YKW3_ONLINE_CHANNEL"]=token;
        start.EnvironmentVariables.Remove("CLOCKWORK_RELAY");
        pump=Pump();
        loop=Task.Run((Func<Task>)Run);
    }

    // One virtual wireless environment per application in the public release.
    // The game owns player names, session discovery, acceptance and party lifetime.
    static string Channel(int app){
        using(var mac=new HMACSHA256(Convert.FromBase64String(PublicGroup.Seed)))
            return Convert.ToBase64String(mac.ComputeHash(new byte[]{2,(byte)app}),0,16).TrimEnd('=').Replace('+','-').Replace('/','_');
    }
    static ulong Mac(byte[] data,int pos){
        ulong m=0;
        for(int i=0;i<6;i++)m=(m<<8)|data[pos+i];
        return m;
    }
    bool Active {get{return mode!=0&&view.ReadInt32(0)==mode&&view.ReadInt32(20)==1;}}
    static bool Valid(byte[] b) {
        if(b.Length<18||b.Length>2005||BitConverter.ToUInt32(b,0)!=0x52415743||b[4]!=2)return false;
        int n=b.Length-18;
        switch(b[5]){
          case 1:return n>=265&&b[282]<=16&&n==265+40*b[282];
          case 2:return n>=41&&n==41+b[58];
          case 3:return n==2;
          case 4:return n>=2&&(n-2)%46==0&&n<=738;
          case 5:case 7:return n==0;
          case 6:return n>=6&&n<=1506;
          default:return false;
        }
    }
    async Task Pump(){
        var welcome=new byte[]{67,87,65,82,1,1,0,0,0,0,0,0,0,0,0};
        while(!stop.IsCancellationRequested){
            var got=await local.ReceiveAsync().ConfigureAwait(false);
            byte[] b=got.Buffer;
            if(!IPAddress.IsLoopback(got.RemoteEndPoint.Address)||b.Length<5||BitConverter.ToUInt32(b,0)!=0x52415743)continue;
            lock(gate){
                long now=clock.ElapsedMilliseconds;
                if(b[4]==0&&b.Length==1200){
                    if(engine!=null&&!engine.Equals(got.RemoteEndPoint)&&now-hello<3500)continue;
                    engine=got.RemoteEndPoint;hello=now;
                    local.Send(welcome,welcome.Length,engine);
                }else if(engine!=null&&engine.Equals(got.RemoteEndPoint)&&Active&&Valid(b)){
                    own=Mac(b,6);
                    if(b[5]!=3)network=Mac(b,12);
                    if(b[5]==1&&!hosting){hosting=true;generation++;queue.Clear();}
                    if(b[5]==5)hosting=false;
                    if(b[5]==2&&view.ReadInt32(24)==0)hostId=0;
                    if(!connected)continue;
                    if(queue.Count>=256)queue.Dequeue();
                    queue.Enqueue(b);
                }
            }
        }
    }

    byte[] Batch(long now){
        lock(gate){
            using(var buf=new MemoryStream())
            using(var w=new BinaryWriter(buf)){
                w.Write((byte)3);w.Write(id);w.Write(++sequence);w.Write(DateTimeOffset.UtcNow.ToUnixTimeSeconds());w.Write(generation);
                while(queue.Count>0 && buf.Length+2+queue.Peek().Length<=32000){
                    var data=queue.Dequeue();
                    w.Write((ushort)data.Length);w.Write(data);
                }
                return buf.ToArray();
            }
        }
    }
    void Accept(byte[] raw){
        if(raw.Length<33||raw.Length>32000||raw[0]!=3)return;
        long other=BitConverter.ToInt64(raw,1),seq=BitConverter.ToInt64(raw,9);
        long age=DateTimeOffset.UtcNow.ToUnixTimeSeconds()-BitConverter.ToInt64(raw,17);
        if(age>120||age< -120||other==id||other==0||seq<=0)return;
        lock(gate){
            int returning=view.ReadInt32(24);
            if((!Active&&returning==0)||!connected||engine==null||mode!=view.ReadInt32(0))return;
            long session=BitConverter.ToInt64(raw,25);
            if(returning!=0&&(other!=hostId||session!=hostGeneration))return;
            Peer peer;
            if(!peers.TryGetValue(other,out peer)){
                if(peers.Count>=64)return;
                peers[other]=peer=new Peer();
            }
            if(seq<=peer.seq)return;
            peer.seq=seq;peer.last=clock.ElapsedMilliseconds;
            int pos=33;
            while(pos+2<=raw.Length){
                int len=BitConverter.ToUInt16(raw,pos);pos+=2;
                if(len<18||len>2005||pos+len>raw.Length)return;
                var b=new byte[len];Buffer.BlockCopy(raw,pos,b,0,len);pos+=len;
                if(!Valid(b))return;
                var addr=Mac(b,12);
                if(Mac(b,6)==own&&own!=0)continue;
                // Beacons are visible to all scanners. JOIN and JOINED are unicast.
                if(b[5]!=1 && (addr==0 || addr!=(b[5]==2||b[5]==3?own:network)))continue;
                if(mode==1){
                    if(b[5]==3&&Mac(b,6)==network&&BitConverter.ToUInt16(b,18)!=0){
                        hostId=other;hostGeneration=session;lastHost=peer.last;
                        view.Write(24,0);
                    }
                    if(b[5]==1&&addr==network&&other==hostId&&session==hostGeneration){
                        lastHost=peer.last;
                        if(returning==1||returning==2){
                            bool open=(b[18+0x17]&2)==0 && b[18+0x1C]<b[18+0x1D];
                            view.Write(24,open?2:1);
                        }
                    }
                    if(returning!=0&&!Active)continue;
                }
                local.Send(b,b.Length,engine);
            }
        }
    }
    async Task Read(Realtime rt,CancellationToken cancel){
        while(!cancel.IsCancellationRequested){
            var bytes=await rt.Next(cancel).ConfigureAwait(false);
            if(bytes.Length==0)Interlocked.Exchange(ref pong,clock.ElapsedMilliseconds);
            else Accept(bytes);
        }
    }
    async Task Write(Realtime rt,CancellationToken cancel){
        long last=-5000,beat=clock.ElapsedMilliseconds;
        Interlocked.Exchange(ref pong,beat);
        while(!cancel.IsCancellationRequested){
            long now=clock.ElapsedMilliseconds;
            if(now-beat>=16000){
                if(now-Interlocked.Read(ref pong)>34000)throw new IOException("Heartbeat timed out");
                await rt.Heartbeat(cancel).ConfigureAwait(false);beat=now;
            }
            bool send=false;
            lock(gate){
                if(now-last>=50){
                    foreach(var p in peers.Where(x=>now-x.Value.last>7500).Select(x=>x.Key).ToArray())peers.Remove(p);
                    int delay=peers.Count<2?55:peers.Count==2?112:195;
                    send=Active&&((queue.Count>0&&now-last>=delay)||now-last>=2100);
                }
            }
            if(send){await rt.SendBatch(Batch(now),cancel).ConfigureAwait(false);last=now;}
            await Task.Delay(8,cancel).ConfigureAwait(false);
        }
    }
    async Task Session(int app,CancellationToken token){
        using(var cancel=CancellationTokenSource.CreateLinkedTokenSource(token))
        using(var rt=new Realtime(Channel(app))){
            Task read=null,write=null;
            try{
                await rt.Connect(cancel.Token).ConfigureAwait(false);
                lock(gate)connected=true;
                read=Read(rt,cancel.Token);write=Write(rt,cancel.Token);
                await (await Task.WhenAny(read,write).ConfigureAwait(false)).ConfigureAwait(false);
            }catch(Exception e){
                Trace.WriteLine(e.GetType().Name);
            }finally{
                lock(gate){connected=false;queue.Clear();}
                cancel.Cancel();
            }
            if(read!=null&&write!=null)try{await Task.WhenAll(read,write).ConfigureAwait(false);}catch(Exception){}
        }
    }
    async Task Run(){
        var t=stop.Token;
        while(!t.IsCancellationRequested){
            int app=view.ReadInt32(0);
            if(app<1||app>3||view.ReadInt32(20)<0){await Task.Delay(100,t).ConfigureAwait(false);continue;}
            lock(gate){
                if(mode!=app){peers.Clear();network=own=0;mode=app;}
            }
            using(var cancel=CancellationTokenSource.CreateLinkedTokenSource(t)){
                var session=Session(app,cancel.Token);
                long shutdown=-1;
                // UDS is closed and reopened by the game during transitions.
                // Keep the socket and the same identity throughout those gaps.
                while(!t.IsCancellationRequested&&!session.IsCompleted&&view.ReadInt32(0)==app){
                    lock(gate){
                        if(view.ReadInt32(24)!=0&&(hostId==0||clock.ElapsedMilliseconds-lastHost>12000))
                            view.Write(24,0);
                    }
                    if(view.ReadInt32(20)>=0||view.ReadInt32(24)!=0)shutdown=-1;
                    else if(shutdown<0)shutdown=clock.ElapsedMilliseconds;
                    else if(clock.ElapsedMilliseconds-shutdown>30000)break;
                    await Task.Delay(80).ConfigureAwait(false);
                }
                cancel.Cancel();
                try{await session.ConfigureAwait(false);}catch(Exception e){Trace.WriteLine(e.GetType().Name);}
                if(view.ReadInt32(0)!=app||view.ReadInt32(20)<0){
                    lock(gate){mode=0;queue.Clear();peers.Clear();own=network=0;hostId=0;hosting=false;view.Write(24,0);}
                }else if(!t.IsCancellationRequested)await Task.Delay(350,t).ConfigureAwait(false);
            }
        }
    }
    public void Dispose(){
        stop.Cancel();local.Close();
        try{Task.WaitAll(pump,loop);}catch(AggregateException){}
        view.Dispose();file.Dispose();stop.Dispose();
    }
}
