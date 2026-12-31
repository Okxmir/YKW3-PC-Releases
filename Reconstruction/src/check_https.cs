// Independent verification tool. It calls Configurer.exe without changing the installation.
// The only eligible server here is the TLS test end on the local loop.
using System;
using System.IO;
using System.Net;
using System.Net.Security;
using System.Linq;
using System.Security.Cryptography.X509Certificates;
using System.Threading;
using YW3PC;

static class ControleHttps {
    static bool Prevu(object sender,X509Certificate cert,X509Chain chain,SslPolicyErrors errors) {
        var request=sender as HttpWebRequest;
        Console.WriteLine("Local TLS, chain check and pinned certificate   "+errors);
        if(request==null || request.RequestUri.Scheme!="https" || request.RequestUri.Host!="127.0.0.1" ||
           request.RequestUri.Port!=adresse.Port || cert==null || chain==null || chain.ChainElements.Count!=1 ||
           !cert.GetRawCertData().SequenceEqual(confiance))return false;
        var identite=chain.ChainElements[0].Certificate;
        var instant=DateTime.UtcNow;
        if(instant<identite.NotBefore.ToUniversalTime()||instant>=identite.NotAfter.ToUniversalTime())return false;
        // Temporary byte pinned anchore in this process only.
        if((errors&~SslPolicyErrors.RemoteCertificateChainErrors)!=0)return false;
        return chain.ChainStatus.All(info=>info.Status==X509ChainStatusFlags.UntrustedRoot ||
                                            info.Status==X509ChainStatusFlags.NoError);
    }
    sealed class Couper : IProgress<Avancement> {
        public readonly CancellationTokenSource Source=new CancellationTokenSource();
        public void Report(Avancement a){if(a.PourMille>7 && a.PourMille<250)Source.Cancel();}
    }
    static Uri adresse;
    static byte[] confiance;
    static int Main(string[] args) {
        try {
            var d=AppDomain.CurrentDomain.BaseDirectory;
            if(args.Length!=4||Directory.Exists(Path.Combine(d,"HD"))||
               !File.Exists(Path.Combine(d,"essai.local")))throw new IOException("Dossier d'essai neuf requis.");
            adresse=new Uri(args[1]);
            if(adresse.Scheme!="https"||adresse.Host!="127.0.0.1"||adresse.Port<1024||adresse.UserInfo!=""||
               adresse.Query!=""||adresse.Fragment!="")throw new IOException("Source de test non locale.");
            confiance=File.ReadAllBytes(args[2]);
            Console.WriteLine("Initial process parameters   "+ServicePointManager.SecurityProtocol);
            ServicePointManager.ServerCertificateValidationCallback=Prevu;
            WebRequest.DefaultWebProxy=null;
            Directory.CreateDirectory(Path.Combine(d,"HD","Commun"));
            var p=new Profil(d,Path.Combine(d,"isole"));
            p.Explorer(args[0]);
            int edition=Array.IndexOf(Profil.Codes,args[3]);
            if(edition<0||!Enumerable.Range(0,5).All(i=>Profil.Edition(p.Sources[i])==i))
                throw new IOException("Five editions expected for the control.");
            p.Choisir(edition);
            if(p.Code!=args[3])throw new IOException("The selection does not match the request.");
            Depot.Definir(p,adresse.AbsoluteUri);
            bool refuse=false;
            try { Depot.Definir(p,"http://127.0.0.1/"); } catch(IOException){refuse=true;}
            if(!refuse||Depot.Reglage(p)!=adresse.AbsoluteUri)throw new IOException("Source control.");
            var coupure=new Couper();
            try {Depot.Installer(p,edition,coupure.Source.Token,coupure);}
            catch(OperationCanceledException){}
            var rep=p.DossierLangue(args[3]);
            var fragment=Directory.GetFiles(rep,"*.part").Single();
            long debut=new FileInfo(fragment).Length;
            if(!coupure.Source.IsCancellationRequested||debut<1048576||Depot.Pret(p,edition))
                throw new IOException("Reprise impossible.");
            File.WriteAllText(Path.Combine(d,"reprise.txt"),debut.ToString());
            Console.WriteLine("HTTPS recovery after "+debut+" octets.");
            Depot.Installer(p,edition,CancellationToken.None,null);
            int compte=Depot.Verifier(p,edition,CancellationToken.None);
            if(compte!=5||!Depot.Pret(p,edition)||Directory.GetFiles(rep,"*.part").Length>0||
               Directory.GetDirectories(Path.Combine(d,"HD","Langues")).Length!=1)
                throw new IOException("Le pack ou le dossier d'arrivée ne correspond pas.");
            Console.WriteLine("Control of the 5 components completed.");
            return 0;
        }catch(Exception e){Console.Error.WriteLine(e);return 1;}
    }
}
