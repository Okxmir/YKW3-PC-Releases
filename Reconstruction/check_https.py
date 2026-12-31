"""Local TLS transfer from the only edition package requested. The Python cryptography module is used for the test certificate."""
from datetime import datetime,timezone,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import argparse,ipaddress,os,json,re,shutil,ssl,subprocess,tempfile,threading,secrets,time
from pathlib import Path
from test_folders import emplacement
from deliver import ROOT,DIST,digest
from cartridges import SPLIT,CODES

def identite(rep):
    from cryptography import x509
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    ident=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"127.0.0.1")])
    now=datetime.now(timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(ident).issuer_name(ident).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=1))
        .not_valid_after(now+timedelta(minutes=30))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.IPv4Address('127.0.0.1'))]),False)
        .add_extension(x509.BasicConstraints(ca=False,path_length=None),True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),False)
        .sign(key,hashes.SHA256()))
    pub=rep/'local.der'
    pub.write_bytes(cert.public_bytes(serialization.Encoding.DER))
    pair=rep/'serveur.pem'
    secret=secrets.token_urlsafe(48).encode('ascii')
    pair.write_bytes(cert.public_bytes(serialization.Encoding.PEM)+key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(secret)))
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(str(pair),password=secret)
    return ctx,pub

def essai(nom,dumps,candidat=False,lg='en'):
    if lg not in CODES:raise ValueError(lg)
    d=emplacement(nom,True)
    fich={vals[1]:(int(vals[2]),vals[3]) for line in (ROOT/'Reconstruction/config/Packs.txt').read_text('ascii').splitlines()
          if (vals:=line.split('\t'))[0]==lg}
    if len(fich)!=5 or shutil.disk_usage(d.parent).free<sum(x[0] for x in fich.values())+8*2**30:
        raise OSError('Insufficient files or space for testing.')
    source=SPLIT/'Langues'/lg
    for k,(taille,_) in fich.items():
        p=source/k
        if p.stat().st_size!=taille or p.is_symlink() or p.resolve().parent!=source.resolve():raise ValueError(p)
    d.mkdir()
    (d/'essai.local').touch(exist_ok=False)
    exe=d/'Configurer.exe'
    binaires=ROOT/'work/build' if candidat else DIST
    shutil.copyfile(binaires/exe.name,exe)
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    app=d/'controle_https.exe'
    subprocess.run([csc,'/nologo','/target:exe','/platform:x64','/optimize+','/codepage:65001',
                    '/r:'+str(exe),'/out:'+str(app),ROOT/'Reconstruction/config/Framework.cs',ROOT/'Reconstruction/src/check_https.cs'],check=True,cwd=d)
    chemin='/'+secrets.token_hex(24)+'/Packs/'
    acces={chemin+lg+'/'+n:n for n in fich}
    journal=[]
    class Service(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            k=acces.get(self.path)
            if not k or self.client_address[0]!='127.0.0.1':
                journal.append(('hors sélection',0,403));self.send_error(403);return
            total=fich[k][0]
            plage=self.headers.get('Range','')
            match=re.fullmatch(r'bytes=(\d+)-',plage)
            deb=int(match.group(1)) if match else 0
            if (plage and not match) or deb>=total:
                journal.append((k,deb,416));self.send_error(416);return
            code=206 if plage else 200
            journal.append((k,deb,code))
            print('GET',lg,k,code,deb,flush=True)
            self.send_response(code)
            self.send_header('Content-Type','application/octet-stream')
            self.send_header('Accept-Ranges','bytes')
            if plage:self.send_header('Content-Range',f'bytes {deb}-{total-1}/{total}')
            self.send_header('Content-Length',str(total-deb))
            self.send_header('Connection','close')
            self.end_headers()
            try:
                with (source/k).open('rb') as f:
                    f.seek(deb)
                    # Limit only the local control server's output to keep the disk.
                    while tranche:=f.read(1024*1024):
                        self.wfile.write(tranche)
                        time.sleep(len(tranche)/(40*1024**2))
            except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError,ssl.SSLEOFError):
                if k!='Traduction.yhd' or deb:raise
    with tempfile.TemporaryDirectory(dir=d) as temp:
        ctx,cert=identite(Path(temp))
        with ThreadingHTTPServer(('127.0.0.1',0),Service) as serveur:
            serveur.socket=ctx.wrap_socket(serveur.socket,server_side=True)
            t=threading.Thread(target=serveur.serve_forever,daemon=True)
            t.start()
            url=f'https://127.0.0.1:{serveur.server_port}'+chemin
            try:
                rc=subprocess.run([app,dumps,url,cert,lg],cwd=d,timeout=500).returncode
                if rc:raise RuntimeError('Échec du client HTTPS local, code '+str(rc))
            finally:serveur.shutdown();t.join()
    part=int((d/'reprise.txt').read_text('ascii'))
    attendus=[('Traduction.yhd',0,200),('Traduction.yhd',part,206)]+[(k,0,200) for k in fich if k!='Traduction.yhd']
    if journal!=attendus or not 0<part<fich['Traduction.yhd'][0]:raise ValueError(journal)
    rep=d/'HD/Langues'/lg
    if set((d/'HD/Langues').iterdir())!={rep}:raise ValueError('Other language installed')
    for n,(taille,sha) in fich.items():
        if (rep/n).stat().st_size!=taille or digest(rep/n)!=sha:raise ValueError(n)
    resultat=dict(configurateur=digest(exe),origine='HTTPS sur 127.0.0.1',langue=lg,reprise=part,
                  requetes_autres_langues=0,fichiers_verifies=len(fich),octets=sum(x[0] for x in fich.values()),requetes=journal)
    (d/'https.json').write_text(json.dumps(resultat,indent=2,ensure_ascii=False),encoding='utf8')
    print('Checked recovery, one language, five complete files and no foreign query.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nom')
    p.add_argument('--editions',type=Path,default=ROOT)
    p.add_argument('--langue',choices=CODES,default='en',help='Une seule édition par essai')
    p.add_argument('--candidat',action='store_true',help='Tester le panneau juste compilé dans work/build')
    opts=p.parse_args()
    essai(opts.nom,opts.editions.resolve(strict=True),opts.candidat,opts.langue)
