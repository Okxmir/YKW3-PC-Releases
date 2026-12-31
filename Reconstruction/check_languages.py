"""Read-only inventory of the languages of the supplied copy. Counts the names of the application separately from those of the manual and system updates. No backup, no personal path, no dialog text is written in the statement."""
import argparse, csv, json, re, struct
from collections import Counter
from pathlib import Path
from deliver import ROOT, ecrire

WORK=ROOT/'work'
INDEX=WORK/'analyses'
LANGUES=('en','fr','it','es','de')
NOMS=('English','Français','Italiano','Español','Deutsch')
ROLES={0:'application',1:'manuel',6:'système',7:'système'}

def controler(ok,detail):
    if not ok: raise ValueError(detail)

def lire(f,start,n,fin):
    controler(0<=start<=fin and 0<=n<=fin-start and n<=8388608,'Table hors limites')
    f.seek(start)
    b=f.read(n)
    controler(len(b)==n,'Table incomplète')
    return b

def u32(b,pos):
    return struct.unpack_from('<I',b,pos)[0]

def partitions(p):
    """The NCSD and RomFS tables are consulted directly on the copy provided."""
    taille=p.stat().st_size
    with p.open('rb') as f:
        h=lire(f,0,512,taille)
        controler(h[256:260] in (b'NCSD',b'NCCH'),'Fichier 3DS ou CXI attendu')
        slots=range(8) if h[256:260]==b'NCSD' else range(1)
        for i in slots:
            if h[256:260]==b'NCSD':
                start,n=(x*512 for x in struct.unpack_from('<II',h,288+8*i))
            else:
                start,n=0,taille
            if not n:continue
            fin=start+n
            controler(fin<=taille,'Partition tronquée')
            nc=lire(f,start,512,fin)
            controler(nc[256:260]==b'NCCH' and nc[398]<=6,'En-tête de partition inconnu')
            unit=512<<nc[398]
            romfs=start+unit*u32(nc,0x1b0)
            end=romfs+unit*u32(nc,0x1b4)
            controler(end<=fin,'RomFS tronqué')
            iv=lire(f,romfs,96,end)
            controler(iv[:4]==b'IVFC' and 0<=u32(iv,76)<32,
                      'Système de fichiers illisible. Seules les copies déjà lisibles sont prises en charge.')
            block=1<<u32(iv,76)
            l3=romfs+((96+u32(iv,8)+block-1)//block)*block
            end=min(end,l3+struct.unpack_from('<Q',iv,68)[0])
            meta=struct.unpack('<10I',lire(f,l3,40,end))
            controler(meta[0]==40,'Table RomFS')
            table=lire(f,l3+meta[7],meta[8],end)
            pos=0
            fichiers=[]
            while pos<len(table):
                controler(pos+32<=len(table),'Entrée RomFS tronquée')
                nom=u32(table,pos+28)
                off,size=struct.unpack_from('<QQ',table,pos+8)
                controler(nom>0 and nom%2==0 and pos+32+nom<=len(table)
                          and l3+meta[9]+off+size<=end,'Fichier hors partition')
                fichiers.append(table[pos+32:pos+32+nom].decode('utf-16le'))
                pos+=(32+nom+3)&~3
            yield i,nc[336:352].split(b'\0')[0].decode('ascii'),fichiers

def noms(arc):
    with (INDEX/(arc+'.tsv')).open('r',encoding='utf-8-sig',newline='') as f:
        return [(p,int(o),int(n)) for p,o,n in csv.reader(f,delimiter='\t')]

def tableau(arc,entrees):
    source=WORK/'extrait/romfs'/arc
    bilan=Counter(fichiers=0,fichiers_avec_texte=0,octets_texte=0)
    with source.open('rb') as f:
        for name,offset,size in entrees:
            if not name.startswith('data/txt/ev/') or not name.endswith('.cfg.bin'):continue
            controler(size>=32,'Configuration de texte trop courte')
            f.seek(offset)
            _,off,n,count=struct.unpack('<IIII',f.read(16))
            f.seek(offset+size-16)
            controler(f.read(4)==b'\x01t2b' and 0<off<=size and off+n<=size and
                      bool(count)==bool(n),'Table de texte inattendue '+name)
            bilan.update(fichiers=1,fichiers_avec_texte=int(n>0),octets_texte=n)
    return dict(bilan)

def inventaire(path):
    part=[]
    app=[]
    for i,code,names in partitions(path):
        item=dict(numero=i,produit=code,role=ROLES.get(i,'autre'),fichiers=len(names))
        if i==0:
            app=names
            item['archives']=sorted(n for n in names if n.endswith('.fa'))
        elif i==1:
            item['contenu']=names
        else:item['paquets_systeme']=sum(n.endswith('.cia') for n in names)
        part.append(item)
    controle=part[0]
    controler(controle['produit']=='CTR-P-ALZP' and controle['archives']==['yw_a.fa','yw_lg_en.fa'],
              'Ce relevé porte spécifiquement sur la copie de work ALZP')
    ex=WORK/'extrait'
    controler(sorted(app)==sorted(f.name for f in (ex/'romfs').rglob('*') if f.is_file()),'Extraction différente')
    b=(ex/'code.bin').read_bytes()
    ic=(ex/'exefs/icon').read_bytes()
    controler(ic.startswith(b'SMDH'),'Informations du titre introuvables')
    commun=noms('yw_a.fa')
    loc=noms('yw_lg_en.fa')
    with (INDEX/'liens.tsv').open('r',encoding='utf8',newline='') as f:
        liens=[(r['name'],r['key']) for r in csv.DictReader(f,delimiter='\t') if r['archive']=='yw_a.fa']
    with (INDEX/'textures.tsv').open('r',encoding='utf8',newline='') as f:
        index={"{hash}_{w}x{h}_f{fmt}".format(**r) for r in csv.DictReader(f,delimiter='\t')}
    rows={}
    for lg,label in zip(LANGUES,NOMS):
        j={'en':1,'fr':2,'it':3,'de':4,'es':5}[lg]
        pat=re.compile(r'(?:^|[_/])'+lg+r'(?=[_./]|$)')
        extra=[p for p,_,_ in commun if pat.search(p)]
        cles={k for n,k in liens if pat.search(n)}
        controler(not cles-index,'Référence absente')
        a='yw_lg_'+lg
        rows[lg]=dict(langue=label,titre_du_menu=ic[8+512*j:136+512*j].decode('utf-16le').split('\x00')[0],
                      archive_du_jeu=a+'.fa' if a+'.fa' in app else None,
                      nom_archive_dans_programme=(a.encode()+b'\0') in b,
                      sons_marques=sum('_'+lg+'.' in n and n.endswith(('.bcstm','.bcsar')) for n in app),
                      fichiers_communs_marques=len(extra),plans_communs=sum('/mm_wmap' in p for p in extra),
                      textures_communes_indexees=len(cles),fichiers_localises_marques=sum(bool(pat.search(p)) for p,_,_ in loc))
    return dict(partitions=part,langues=rows,
                scenes={a:tableau(a,files) for a,files in [('yw_a.fa',commun),('yw_lg_en.fa',loc)]},
                lecture='Les titres du menu 3DS et quelques images communes existent en plusieurs langues. '
                        'Les entrées sous data/txt/ev sont distinguées selon la présence effective d’une zone de texte. '
                        'Le nombre de sons est celui des fichiers dont le nom contient le suffixe de langue.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cartouche',type=Path)
    parser.add_argument('--sortie',type=Path)
    args=parser.parse_args()
    data=inventaire(args.cartouche)
    document=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if args.sortie:ecrire(args.sortie,document)
    print(document)
if __name__=='__main__':main()
