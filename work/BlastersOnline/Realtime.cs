using System;
using System.IO;
using System.Text;
using System.Net.WebSockets;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Windows.Security.Cryptography;
using Windows.Security.Cryptography.Core;
using System.Security.Cryptography;

internal sealed class Invitation {
    readonly CryptographicKey key;
    public readonly string Topic;
    static byte[] Bytes(Windows.Storage.Streams.IBuffer b) {
        byte[] v; CryptographicBuffer.CopyToByteArray(b,out v); return v;
    }
    static string Encode(byte[] b) {return Convert.ToBase64String(b).TrimEnd('=').Replace('+','-').Replace('/','_');}
    public static string Create(){return Encode(Bytes(CryptographicBuffer.GenerateRandom(16)));}
    public Invitation(string code) {
        if(code==null||code.Length!=22) throw new FormatException("Paste a complete 22-character invite.");
        byte[] seed=Convert.FromBase64String(code.Replace('-','+').Replace('_','/')+"==");
        if(seed.Length!=16||Encode(seed)!=code) throw new FormatException("Invalid invite.");
        using(var sha=SHA256.Create()) Topic="realtime:bt1-"+Encode(sha.ComputeHash(seed));
        var provider=SymmetricKeyAlgorithmProvider.OpenAlgorithm(SymmetricAlgorithmNames.AesGcm);
        key=provider.CreateSymmetricKey(CryptographicBuffer.CreateFromByteArray(seed));
    }
    public string Seal(byte[] raw) {
        var iv=CryptographicBuffer.GenerateRandom(12);
        var body=CryptographicEngine.EncryptAndAuthenticate(key,CryptographicBuffer.CreateFromByteArray(raw),iv,null);
        using(var f=new MemoryStream()){
            foreach(var part in new[]{iv,body.AuthenticationTag,body.EncryptedData}){var bytes=Bytes(part);f.Write(bytes,0,bytes.Length);}
            return Convert.ToBase64String(f.ToArray());
        }
    }
    public byte[] Open(string s) {
        if(string.IsNullOrEmpty(s)||s.Length>50000)return null;
        try{
            var b=Convert.FromBase64String(s);
            if(b.Length<29)return null;
            var iv=new byte[12];var tag=new byte[16];var enc=new byte[b.Length-28];
            Buffer.BlockCopy(b,0,iv,0,12);Buffer.BlockCopy(b,12,tag,0,16);Buffer.BlockCopy(b,28,enc,0,enc.Length);
            return Bytes(CryptographicEngine.DecryptAndAuthenticate(key,CryptographicBuffer.CreateFromByteArray(enc),
                CryptographicBuffer.CreateFromByteArray(iv),CryptographicBuffer.CreateFromByteArray(tag),null));
        }catch(Exception){return null;}
    }
}

internal sealed class Realtime : IDisposable {
    readonly ClientWebSocket ws=new ClientWebSocket();
    readonly Invitation invite;
    readonly JavaScriptSerializer parser=new JavaScriptSerializer{MaxJsonLength=65536,RecursionLimit=12};
    readonly JavaScriptSerializer writer=new JavaScriptSerializer();
    int nextRef;
    public Realtime(string code){System.Net.ServicePointManager.SecurityProtocol=System.Net.SecurityProtocolType.Tls12;invite=new Invitation(code);}
    async Task Send(string topic,string evt,object payload,CancellationToken cancel){
        string id=(++nextRef).ToString();
        byte[] data=Encoding.UTF8.GetBytes(writer.Serialize(new {topic=topic,@event=evt,payload=payload,@ref=id}));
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
        return parser.Deserialize<Dictionary<string,object>>(Encoding.UTF8.GetString(read,0,n));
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
            var u=new Uri("wss://"+Project.Host+"/realtime/v1/websocket?apikey="+Project.Key+"&vsn=1.0.0");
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

