using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Collections.Generic;
using System.Text;
using System.Diagnostics;
using System.Windows;

namespace YW3PC {
    public sealed class Profil {
        public readonly string Racine, Donnees, Fichier;
        public string Jeu {get {return Path.Combine(Racine,"YoKaiWatch3.exe");}}
        public const ulong Numero=0x00040000001d6800UL;
        public readonly Dictionary<string,string> Reglages = new Dictionary<string,string>(StringComparer.Ordinal);
        public static readonly string[] Codes={"en","fr","de","it","es"};
        public static readonly string[] Produits={"ALZP","ALZF","ALZD","ALZI","ALZS"};
        public static readonly string[] Langues={"English","Français","Deutsch","Italiano","Español"};
        public static readonly string[] Libelles={"anglais","français","allemand","italien","espagnol"};
        public readonly string[] Sources=new string[5];
        int selection=-1;
        public int Selection{get{return selection;}}
        public string Cartouche{
            get{return selection>=0?Sources[selection]??"":"";}
            set{
                int i=Edition(value);
                if(i<0){if(String.IsNullOrEmpty(value)){selection=-1;return;}
                    throw new InvalidDataException("No European edition compatible in this file.");}
                Sources[i]=Path.GetFullPath(value);selection=i;
                Inventaire();
            }
        }
        public string Code{get{return selection<0?"":Codes[selection];}}
        public string Langue{get{return selection<0?"":Langues[selection];}}
        public bool Multilingue { get {return Directory.Exists(Path.Combine(Racine,"HD","Commun"));} }
        public string DossierLangue(string code){return Path.Combine(Racine,"HD","Langues",code);}
        public void Choisir(int n){
            if(n<0||n>=Sources.Length||Edition(Sources[n])!=n)
                throw new InvalidOperationException("Check the file for this edition.");
            selection=n;Inventaire();
        }
        public static string NumeroEdition(int i){
            if(i<0||i>4)throw new ArgumentOutOfRangeException();
            return (Numero+(ulong)i*256).ToString("x16",CultureInfo.InvariantCulture);
        }
        public int Packs, Films, Variantes, Lettrages;
        public bool Test;
        public Profil(string racine,string dossierTest) {
            Racine=Path.GetFullPath(racine).TrimEnd('\\');
            Test=!String.IsNullOrEmpty(dossierTest);
            Donnees=Test ? dossierTest : Path.Combine(Racine,"Donnees");
            Fichier=Path.Combine(Donnees,"settings.ini");
            if(File.Exists(Fichier)){
                foreach(string line in File.ReadAllLines(Fichier,Encoding.UTF8)){
                    int pos=line.IndexOf('=');
                    if(pos>0) Reglages[line.Substring(0,pos)]=line.Substring(pos+1);
                }
            }
            for(int i=0;i<5;i++){
                string file=Lire("dump."+NumeroEdition(i),"");
                if(Edition(file)==i)Sources[i]=file;
            }
            string ancienne=Lire("game_path","");
            int retenue=Edition(ancienne);
            if(retenue>=0)Sources[retenue]=ancienne;
            Explorer(Racine);
            Explorer(Path.GetDirectoryName(Racine));
            if(retenue>=0)Explorer(Path.GetDirectoryName(ancienne));
            if(retenue<0)retenue=Array.FindIndex(Sources,p=>!String.IsNullOrEmpty(p));
            selection=retenue;
            Inventaire();
        }
        public void Explorer(string folder) {
            if(String.IsNullOrEmpty(folder)||!Directory.Exists(folder))return;
            try{
                foreach(string fichier in Directory.EnumerateFiles(folder)){
                    string ext=Path.GetExtension(fichier).ToLowerInvariant();
                    if(ext!=".3ds"&&ext!=".cci"&&ext!=".cxi")continue;
                    int i=Edition(fichier);
                    if(i>=0&&Edition(Sources[i])!=i)Sources[i]=fichier;
                }
            }catch(UnauthorizedAccessException){}catch(IOException){}
        }
        public void Inventaire(){
            Packs=Films=Variantes=Lettrages=0;
            string hd=Path.Combine(Racine,"HD");
            if(Multilingue) {
                LirePacks(Path.Combine(hd,"Commun"));
                if(selection>=0)LirePacks(DossierLangue(Code));
            } else if(selection==0)LirePacks(hd);
        }
        void LirePacks(string hd) {
            if(Directory.Exists(hd)){
                Lettrages+=LireLettrage(Path.Combine(hd,"Enseignes.yhp"));
                foreach(string file in Directory.EnumerateFiles(hd,"*.yhd"))
                    if(IndexValide(file,"YWHDTX02",32))Packs++;
                foreach(string file in Directory.EnumerateFiles(hd,"*.yhv"))
                    if(IndexValide(file,"YWHDFM02",48)&&IndexValide(Path.ChangeExtension(file,".yht"),"YWHDTM02",0)){
                        Films++;
                        if(IndexValide(Path.ChangeExtension(file,".yvc"),"YWHDVC02",48))Variantes++;
                    }
            }
        }
        // A fast, read-only check at startup. Full SHA-256 verification is
        // performed separately and only when requested from the Files page.
        // The small lettering overlay uses one checksummed zstd stream.
        // Leave decompression to the renderer and full integrity to Verify.
        public static int LireLettrage(string file) {
            if(!File.Exists(file))return 0;
            try{
                using(var f=new BinaryReader(new FileStream(file,FileMode.Open,FileAccess.Read,FileShare.Read))){
                    if(f.BaseStream.Length<26||f.BaseStream.Length>16*1024*1024||
                       Encoding.ASCII.GetString(f.ReadBytes(8))!="YWHDSG01")return 0;
                    uint count=f.ReadUInt32();
                    if(count<1||count>4096||f.ReadUInt32()!=32||f.ReadUInt32()!=0xFD2FB528)return 0;
                    if((f.ReadByte()&4)==0)return 0;
                    return (int)count;
                }
            }catch(IOException){return 0;}catch(UnauthorizedAccessException){return 0;}
        }
        public static bool IndexValide(string file,string magic,int size){
            if(!File.Exists(file))return false;
            try{
                using(var f=new BinaryReader(new FileStream(file,FileMode.Open,FileAccess.Read,FileShare.Read))){
                    if(f.BaseStream.Length<16||Encoding.ASCII.GetString(f.ReadBytes(8))!=magic)return false;
                    long n=f.ReadUInt32(), stride=f.ReadUInt32();
                    if(n<1||n>90000)return false;
                    if(size==0)return n<=30000&&(stride==1||stride==2)&&f.BaseStream.Length==16+216*stride*n;
                    if(stride!=size||f.BaseStream.Length<=16+stride*n)return false;
                    long start=16+stride*n;
                    long field=size==32?16:24;
                    f.BaseStream.Position=16+field;
                    if(f.ReadInt64()!=start)return false;
                    f.BaseStream.Position=16+(n-1)*stride+field;
                    long last=f.ReadInt64(),length=f.ReadUInt32();
                    return last>=start&&length>0&&last==f.BaseStream.Length-length;
                }
            }catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
        }
        public string Lire(string key,string def){
            string value;
            return Reglages.TryGetValue(key,out value)?value:def;
        }
        public bool Oui(string key,bool def){return Lire(key,def?"1":"0")=="1";}
        public int Nombre(string key,int def){
            int n;
            return Int32.TryParse(Lire(key,""),NumberStyles.Integer,CultureInfo.InvariantCulture,out n)?n:def;
        }
        public void Set(string key,int n){Reglages[key]=n.ToString(CultureInfo.InvariantCulture);}
        public void Set(string key,bool b){Set(key,b?1:0);}
        public static bool Compatible(string p){return Edition(p)>=0;}
        public static int Edition(string p){
            if(String.IsNullOrEmpty(p)||!File.Exists(p))return -1;
            try{
                using(BinaryReader f=new BinaryReader(new FileStream(p,FileMode.Open,FileAccess.Read,FileShare.Read))){
                    long start=0;
                    f.BaseStream.Position=0x100;
                    uint magic=f.ReadUInt32();
                    if(magic==0x4453434eu){
                        f.BaseStream.Position=0x120;
                        start=(long)f.ReadUInt32()*512;
                        if(start<512||start+0x200>f.BaseStream.Length)return -1;
                        f.BaseStream.Position=start+0x100;
                        magic=f.ReadUInt32();
                    }
                    if(magic!=0x4843434eu)return -1;
                    long size=(long)f.ReadUInt32()*512;
                    if(size<1024||start+size>f.BaseStream.Length)return -1;
                    f.BaseStream.Position=start+0x118;
                    ulong id=f.ReadUInt64();
                    f.BaseStream.Position=start+0x150;
                    string produit=Encoding.ASCII.GetString(f.ReadBytes(16)).TrimEnd('\0');
                    f.BaseStream.Position=start+0x1B0;
                    long rp=(long)f.ReadUInt32()*512,rs=(long)f.ReadUInt32()*512;
                    if(rp+rs>size||rs<96)return -1;
                    f.BaseStream.Position=start+rp;
                    if(f.ReadUInt32()!=0x43465649)return -1;
                    for(int i=0;i<5;i++)
                        if(id==Numero+(ulong)i*256 && produit=="CTR-P-"+Produits[i])return i;
                    return -1;
                }
            }catch(IOException){return -1;}catch(UnauthorizedAccessException){return -1;}
        }
        public void Ecrire(){
            Directory.CreateDirectory(Donnees);
            Directory.CreateDirectory(Path.Combine(Donnees,"sauvegardes"));
            Reglages["game_path"]=Cartouche;
            for(int i=0;i<5;i++)if(Edition(Sources[i])==i)Reglages["dump."+NumeroEdition(i)]=Sources[i];
            if(selection>=0)Set("language",selection+1);
            Set("show_launcher",false);Set("gpu_renderer",true);
            Set("check_updates",false);Set("ai_upscale",false);
            string tmp=Fichier+"."+Guid.NewGuid().ToString("N")+".tmp";
            string[] lines=Reglages.OrderBy(kv=>kv.Key,StringComparer.Ordinal).Select(kv=>kv.Key+"="+kv.Value).ToArray();
            File.WriteAllLines(tmp,lines,new UTF8Encoding(false));
            if(File.Exists(Fichier)){
                string stamp=DateTime.Now.ToString("yyyyMMdd-HHmmss-fffffff",CultureInfo.InvariantCulture);
                File.Replace(tmp,Fichier,Path.Combine(Donnees,"sauvegardes","settings-"+stamp+".ini"));
            }else File.Move(tmp,Fichier);
        }
        public bool JeuEnCours(){
            foreach(var proc in Process.GetProcessesByName("YoKaiWatch3")){
                using(proc){
                    try{
                        if(String.Equals(Jeu,proc.MainModule.FileName,StringComparison.OrdinalIgnoreCase))return true;
                    }catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}
                }
            }
            return false;
        }
    }
}
