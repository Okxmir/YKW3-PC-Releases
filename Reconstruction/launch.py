"""Click Play WPF in an accented test folder. The game remains in isolated control mode."""
from pathlib import Path
import argparse,os,json,re,subprocess,time,shutil,zipfile
from trial import WORK,ROOT,find_rom
from deliver import DIST,PROOF,digest

def extraire_installeur(archive,root):
    """Extract and check all files, including HD resources, in a new directory."""
    from package_build import DOSSIER,MANIFESTE,catalogue,sommes
    local=catalogue()
    with zipfile.ZipFile(archive,'r') as z:
        full=DOSSIER+MANIFESTE
        actual=set(z.namelist())
        if len(z.infolist())!=len(actual) or actual!={DOSSIER+n for n in local}|{full}:
            raise ValueError('Content of the IPZ different from the qualified file')
        table=z.read(full)
        if table!=(DIST/MANIFESTE).read_bytes():raise ValueError(MANIFESTE)
        hashes=sommes(table)
        if set(hashes)!=set(local):raise ValueError('Inventaire non concordant')
        with (root/MANIFESTE).open('xb') as f:f.write(table)
        extracted=[]
        hd=0
        octets=sum(p.stat().st_size for p in local.values())+len(table)
        if shutil.disk_usage(root).free<octets+2**31:raise OSError('Verification volume too small')
        for n,p in local.items():
            dest=root/n
            if z.getinfo(DOSSIER+n).file_size!=p.stat().st_size:raise ValueError(n)
            dest.parent.mkdir(parents=True,exist_ok=True)
            if n.startswith('HD/'):hd+=1
            if p.stat().st_size>500_000_000:print('Decompression and control',n,flush=True)
            with z.open(DOSSIER+n) as src,dest.open('xb') as out:
                shutil.copyfileobj(src,out,length=4*2**20)
            extracted.append(n)
            if dest.stat().st_nlink!=1 or dest.samefile(p) or digest(dest)!=hashes[n]:
                raise ValueError(n+' après extraction')
    if hd!=32 or len(extracted)!=len(local):raise ValueError('Incomplete extraction')
    return dict(archive=archive.name,fichiers_extraits=len(extracted)+1,ressources_hd_extraites=hd,
                octets_extraits=octets,liens_physiques=0)

def run(name,rom,archive=None,candidat=False,installer=False):
    from editions import SPLIT,identifier,ED
    from catalog import noms,CAT
    lg=identifier(rom)
    if lg not in ED:raise ValueError(rom)
    if archive and candidat:raise ValueError('Only one verification mode')
    if archive:installer=True
    if not re.fullmatch(r'[A-Za-z0-9_-]+',name):raise ValueError(name)
    from test_folders import emplacement
    # The preliminary launcher check uses a read-only link to the local packs.
    # An archive check is always an independent extraction on the selected volume.
    trial=emplacement(name,True) if archive else WORK/'essais'/name
    if trial.exists():raise FileExistsError(trial)
    root=trial/'Vérification locale'/'YoKaiWatch3'
    hd=root/'HD'
    hd.mkdir(parents=True)
    links=json.loads((PROOF/'liaison.json').read_text('utf8'))['build']
    preuve={}
    if archive:
        preuve=extraire_installeur(archive,root)
        print(preuve,flush=True)
    else:
        for src in DIST.iterdir():
            if src.name.lower() in links:
                if digest(src)!=links[src.name.lower()]['sha256']:raise ValueError(src)
                b=WORK/'build'/src.name if candidat and src.suffix.lower()=='.exe' else src
                shutil.copyfile(b,root/src.name)
        src_hd=SPLIT if candidat else DIST/'HD'
        (hd/'Commun').mkdir()
        for src in (src_hd/'Commun').iterdir():
            if src.suffix in ('.yhd','.yht','.yhv','.yvc'):(hd/'Commun'/src.name).hardlink_to(src)
        if len(list((hd/'Commun').iterdir()))!=32:raise ValueError('Inventaire commun')
        if candidat and not installer:
            # Generate the isolated profile receipt from the verified candidate.
            # The five files in the repository do not include any installation receipts.
            from install_language import locale
            locale(lg,root)
        elif not installer:
            rep=hd/'Langues'/lg
            rep.mkdir(parents=True)
            for n in noms(lg):(rep/n).hardlink_to(src_hd/'Langues'/lg/n)
            shutil.copyfile(src_hd/'Langues'/lg/'installe.txt',rep/'installe.txt')
    if installer and (hd/'Langues').exists():raise ValueError('The test requires a folder without a localized package.')
    (root/'essai.local').touch()
    (trial/'cmd').write_text('wait 550\nhold a 12\nwait 530\nuntil titre 640\nshot titre\nwait 25\nhold a 12\nuntil journal 512\nwait 117\nshot choix\nwait 52\nquit\n','ascii')
    outil=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319'
    exe=root/'controle_lancement.exe'
    src=ROOT/'Reconstruction/src/check_launch.cs'
    cmd=[outil/'csc.exe','/nologo','/target:exe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(exe),
         '/r:'+str(root/'Configurer.exe'),'/r:'+str(outil/'System.Xaml.dll'),
         *['/r:'+str(outil/'WPF'/(i+'.dll')) for i in ('WindowsBase','PresentationCore','PresentationFramework')],ROOT/'Reconstruction/config/Framework.cs',src]
    subprocess.run(cmd,check=True)
    profile=root/'Donnees'
    env={**os.environ,'YKW3_TEST_DATA':str(profile),'YW2_FPS':'1','YW2_CONTROL':str(trial),
        'YKW3_MOVIE_TRACE':'1','YKW3_TEXTURE_TRACE':'1','YW2_DUMP_HD':'1'}
    env.pop('YKW3_TEST_PACK',None)
    env.pop('YKW3_ORIGINAL',None)
    start=time.monotonic()
    with (trial/'jeu.log').open('wb') as log:
        proc=subprocess.Popen([exe,rom],cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,
                         stdin=subprocess.DEVNULL,stdout=log,stderr=log,env=env)
        print(name,'WPF',proc.pid,flush=True)
        try:
            rc=proc.wait(timeout=410 if installer else 155)
        except subprocess.TimeoutExpired:
            (profile/'fin').touch()
            try:rc=proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait()
                raise
    print((trial/'jeu.log').read_text('utf8',errors='replace')[-440:])
    if rc!=0:raise ValueError(rc)
    conf=(profile/'settings.ini').read_text('utf-8-sig').splitlines()
    for setting in ['resolution=5','single_screen=1','window_height=1080','game_path='+str(rom)]:
        if setting not in conf:raise ValueError(setting)
    if 'language='+str(ED[lg][2]) not in conf:raise ValueError('Language not preserved')
    repertoire=hd/'Langues'/lg
    if set(x.name for x in (hd/'Langues').iterdir())!={lg}:raise ValueError('Other language installed')
    objets=[r.split('\t') for r in CAT.read_text('ascii').splitlines() if r.startswith(lg+'\t')]
    if len(objets)!=5 or set(r[1] for r in objets)!=set(noms(lg)):raise ValueError('Catalogue')
    if set(x.name for x in repertoire.iterdir())-set(noms(lg))-{'installe.txt','controle.lock'}:raise ValueError('Overfile')
    for _,n,size,sha in objets:
        f=repertoire/n
        if not f.is_file() or f.stat().st_size!=int(size) or (installer and (f.stat().st_nlink!=1 or digest(f)!=sha)):
            raise ValueError(n)
    if not (repertoire/'installe.txt').is_file():raise ValueError('Received absent')
    modes=[]
    from PIL import Image
    for shot in ['titre','choix']:
        with Image.open(trial/(shot+'.png')) as im:
            im.load()
            if im.size!=(1920,1080): raise ValueError(im.size)
        modes.append((trial/(shot+'.zones')).read_text('utf8').splitlines()[0])
    if modes!=['titre','journal']:raise ValueError(modes)
    trace=(profile/'chargement.tsv').read_text('utf8')
    data=dict(clic='Jouer',code_retour=rc,dossier_accentue=True,format='1920x1080',ecrans=modes,
         images=trace.count('image\t'),lectures_video=trace.count('film\t'),secondes=round(time.monotonic()-start,2))
    if not data['images'] or not data['lectures_video']:raise ValueError(data)
    data.update(edition=lg,produit=ED[lg][0],pack_installe_au_clic=installer,langues_presentes=[lg],
                controle_sha256_complement=installer,fichiers_langue=len(objets),octets_complement=sum(int(r[2]) for r in objets))
    data.update(preuve)
    with (trial/'preuve.json').open('x') as out:json.dump(data,out,indent=2)
    print(data)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nom')
    p.add_argument('--rom',type=Path)
    p.add_argument('--archive',type=Path,help='ZIP final déjà contrôlé en totalité')
    p.add_argument('--candidat',action='store_true',help='Essayer les exécutables avant déploiement')
    p.add_argument('--installer',action='store_true',help='Démarrer sans langue installée')
    opt=p.parse_args()
    run(opt.nom,opt.rom.resolve(strict=True) if opt.rom else find_rom(),opt.archive,opt.candidat,opt.installer)
