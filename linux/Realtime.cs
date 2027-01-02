using System;
using System.IO;
using System.Text;
using System.Net.WebSockets;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Text.Json;
using System.Security.Cryptography;

internal sealed class Invitation {
    readonly byte[] key;
    public readonly string Topic;
    static string Encode(byte[] b) => Convert.ToBase64String(b).TrimEnd('=').Replace('+','-').Replace('/','_');
    public Invitation(string code) {
        if(code?.Length!=22) throw new FormatException("Invalid invitation.");
        key=Convert.FromBase64String(code.Replace('-','+').Replace('_','/')+"==");
        if(key.Length!=16 || Encode(key)!=code)throw new FormatException("Invalid invitation.");
        Topic="realtime:bt1-"+Encode(SHA256.HashData(key));
    }
    public string Seal(byte[] raw) {
        var b=new byte[28+raw.Length];
        RandomNumberGenerator.Fill(b.AsSpan(0,12));
        using var aes=new AesGcm(key,16);
        aes.Encrypt(b.AsSpan(0,12),raw,b.AsSpan(28),b.AsSpan(12,16));
        return Convert.ToBase64String(b);
    }
    public byte[] Open(string s) {
        if(string.IsNullOrEmpty(s)||s.Length>50000)return null;
        try{
            var b=Convert.FromBase64String(s);
            if(b.Length<29)return null;
            var raw=new byte[b.Length-28];
            using var aes=new AesGcm(key,16);
            aes.Decrypt(b.AsSpan(0,12),b.AsSpan(28),b.AsSpan(12,16),raw);
            return raw;
        }catch(FormatException){return null;}catch(CryptographicException){return null;}
    }
}

internal sealed class Realtime : IDisposable {
    readonly ClientWebSocket ws=new ClientWebSocket();
    readonly Invitation invite;
    static Dictionary<string,object> Fields(JsonElement item) {
        var fields=new Dictionary<string,object>();
        if(item.ValueKind==JsonValueKind.Object)
            foreach(var pair in item.EnumerateObject())
                if(pair.Value.ValueKind==JsonValueKind.String)fields[pair.Name]=pair.Value.GetString();
                else if(pair.Value.ValueKind==JsonValueKind.Object)fields[pair.Name]=Fields(pair.Value);
        return fields;
    }
    int nextRef;
    public Realtime(string code){invite=new Invitation(code);}
    async Task Send(string topic,string evt,object payload,CancellationToken cancel){
        string id=(++nextRef).ToString();
        byte[] data=Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new {topic=topic,@event=evt,payload=payload,@ref=id}));
        using(var limit=CancellationTokenSource.CreateLinkedTokenSource(cancel)){
            limit.CancelAfter(5000);
            await ws.SendAsync(new ArraySegment<byte>(data),WebSocketMessageType.Text,true,limit.Token).ConfigureAwait(false);
        }
    }
    public Task Heartbeat(CancellationToken t){return Send("phoenix","heartbeat",new {},t);}
    public Task SendBatch(byte[] body,CancellationToken t){
        return Send(invite.Topic,"broadcast",new {type="broadcast",@event="bt",payload=new {packet=invite.Seal(body)}},t);
    }
    readonly byte[] read=new byte[65536];
    async Task<Dictionary<string,object>> Receive(CancellationToken t){
        int n=0;
        for(;;){
            var x=await ws.ReceiveAsync(new ArraySegment<byte>(read,n,read.Length-n),t).ConfigureAwait(false);
            if(x.MessageType!=WebSocketMessageType.Text)throw new IOException("Realtime disconnected");
            n+=x.Count;
            if(x.EndOfMessage)break;
            if(n>=read.Length)throw new IOException("Overlong message");
        }
        using var doc=JsonDocument.Parse(read.AsMemory(0,n),new JsonDocumentOptions{MaxDepth=12});
        return Fields(doc.RootElement);
    }
    static string Str(Dictionary<string,object> a,string k){
        object v;return a!=null&&a.TryGetValue(k,out v)?v as string:null;
    }
    static Dictionary<string,object> Payload(Dictionary<string,object> a){
        object v;return a!=null&&a.TryGetValue("payload",out v)?v as Dictionary<string,object>:null;
    }
    public async Task Connect(CancellationToken t) {
        using(var limit=CancellationTokenSource.CreateLinkedTokenSource(t)){
            limit.CancelAfter(12000);
            var u=new Uri("wss://"+Online.Profile.Host+"/realtime/v1/websocket?apikey="+Uri.EscapeDataString(Online.Profile.Key)+"&vsn=1.0.0");
            await ws.ConnectAsync(u,limit.Token).ConfigureAwait(false);
            await Send(invite.Topic,"phx_join",new {config=new {broadcast=new {self=false,ack=false},
                presence=new {enabled=false,key=""},postgres_changes=new object[0],@private=false}},limit.Token).ConfigureAwait(false);
            for(;;){
                var msg=await Receive(limit.Token).ConfigureAwait(false);
                if(Str(msg,"topic")!=invite.Topic)continue;
                if(Str(msg,"event")=="phx_reply" && Str(msg,"ref")=="1"){
                    if(Str(Payload(msg),"status")=="ok")return;
                    throw new IOException("Channel refused. Check Realtime access.");
                }
            }
        }
    }
    public async Task<byte[]> Next(CancellationToken t){
        for(;;){
            var msg=await Receive(t).ConfigureAwait(false);
            string evt=Str(msg,"event");
            if(evt=="phx_error"||evt=="phx_close"||Str(Payload(msg),"status")=="error")throw new IOException("Realtime channel closed");
            if(evt=="phx_reply" && Str(msg,"topic")=="phoenix")return new byte[0];
            if(evt!="broadcast"||Str(msg,"topic")!=invite.Topic||Str(Payload(msg),"event")!="bt")continue;
            var p=invite.Open(Str(Payload(Payload(msg)),"packet"));
            if(p!=null)return p;
        }
    }
    public void Dispose(){ws.Dispose();}
}
