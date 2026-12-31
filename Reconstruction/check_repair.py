"""Bad language, file of good size damaged then selective repair in a new profile."""
from pathlib import Path
import argparse, json, os, re, shutil, subprocess
from catalog import noms
from check_switching import etat,LOCAL,ROOT,PROOF,SPLIT,SRC,digest,ecrire,require,version

def essai(nom,editions,candidat=None):
    source,build=version(candidat)
    require(re.fullmatch(r'[A-Za-z0-9_-]+',nom),nom)
    t=LOCAL/nom
    t.mkdir()
    hd=t/'HD'
    (hd/'Commun').mkdir(parents=True)
    rep=hd/'Langues'/'fr'
    rep.mkdir(parents=True)
    (t/'essai.local').touch()
    f='Enseignes.yhp'
    fr=SPLIT/'Langues'/'fr'
    en=SPLIT/'Langues'/'en'
    # The four correct files are read links.
    # samples and file to repair have their own bytes.
    for n in noms('fr'):
        if n!=f:(rep/n).hardlink_to(fr/n)
    initial=etat(rep)
    (rep/f).write_bytes(b'Fichier de controle incomplet\n')
    for s in ('autre','illisible','conforme'):
        d=t/s/'fr'
        d.mkdir(parents=True)
        if s=='illisible':
            contenu=bytearray((fr/f).read_bytes())
            contenu[len(contenu)//2]^=1
            (d/f).write_bytes(contenu)
        else:shutil.copyfile((en if s=='autre' else fr)/f,d/f)
    require((t/'illisible'/'fr'/f).stat().st_size==(fr/f).stat().st_size and
            digest(t/'illisible'/'fr'/f)!=digest(fr/f),'Essai de même taille')
    exe=t/'Configurer.exe'
    shutil.copyfile(source/exe.name,exe)
    sha=digest(exe)
    require(sha==build['configurer.exe']['sha256'],'Version du configurateur')
    helper=t/'controle_reparation.exe'
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([csc,'/nologo','/target:exe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(helper),
                   '/r:'+str(exe),SRC/'config/Framework.cs',SRC/'src/check_repair.cs'],check=True)
    subprocess.run([helper,editions],check=True,cwd=t,env=dict(os.environ,YKW3_TEST_DATA=str(t/'Donnees')))
    final=etat(rep)
    require(len(initial)==4 and all(final[k]==v for k,v in initial.items()),'Retéléchargement de fichiers corrects')
    require(digest(rep/f)==digest(fr/f) and digest(next(rep.glob('*.invalide')))==digest(t/'illisible'/'fr'/f),
            'Fichiers réparé et écarté')
    ecrire(PROOF/'reparation.json',json.dumps(dict(configurateur=sha,edition='fr',autre_langue_refusee='en',
         ecart_un_bit_refuse=True,ancien_fichier_sauvegarde=True,fichiers_inchanges=len(initial),
         fichiers_repares={f:(rep/f).stat().st_size},fichiers_verifies=5),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nom')
    p.add_argument('--editions',type=Path,default=ROOT,help='Dossier des cinq cartouches personnelles')
    p.add_argument('--candidat',help='Essai du lanceur validé avec les deux exécutables de work')
    args=p.parse_args()
    essai(args.nom,args.editions.resolve(strict=True),args.candidat)
