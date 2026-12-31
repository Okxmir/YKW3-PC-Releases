"""ZIP64 private installation from the only explicitly planned delivery files."""
import argparse,hashlib,json,re,shutil,time,zipfile
from pathlib import Path
from deliver import DIST,PROOF,ROOT,PACKAGES,digest,ecrire

FICHES=('liaison','controle-images','controle-films','lecteur-films','films-jeu','etalonnage','lecteur-variantes','lecteur-textures','locations','enseignes','portraits','comparaisons','fidelite','usage-final','mesures','extraction','mobiclip','icones','verification','editions','ouvertures','retouches-eu','separation','lecteur-eu','generiques-eu','voix-eu','europe','bascule','reparation','cartes-eu','parcours','instruments','avis')
OUTILS=('addons.py','Verify.ps1')
SRC=ROOT/'Reconstruction'
MANIFESTE='SHA256SUMS.txt'
CHUNK=4*1024*1024
DOSSIER='YoKaiWatch3/'
def lecture(p):
    return json.loads(p.read_text(encoding='utf8'))

def fournir(nom):
    if not re.fullmatch('[a-zA-Z0-9._/-]+',nom) or '..' in nom or nom.startswith('/') or '//' in nom:
        raise ValueError(nom)
    path=DIST/nom
    if not path.resolve(strict=True).is_relative_to(DIST.resolve()) or path.is_symlink() or not path.is_file():
        raise ValueError(nom)
    if path.stat().st_size==0:raise ValueError(nom+' vide')
    return path

def liste():
    liens=lecture(PROOF/'liaison.json')
    if len(liens['build'])!=15 or liens['fonctions_liees']!=38741 or liens['manquantes']:
        raise ValueError('Control of incomplete executables')
    files={p.name.lower():p for p in DIST.iterdir() if p.is_file()}
    for key,info in liens['build'].items():
        if not re.fullmatch(r'[a-z0-9_]+[.](?:exe|dll)',key): raise ValueError(key)
        p=files[key]
        if digest(p)!=info['sha256']:raise ValueError(p)
        yield p.name
    for licence in ['Clockwork','Composants','Dear-ImGui',*PACKAGES]:
        yield 'Licences/'+licence+'.txt'
    images=lecture(PROOF/'controle-images.json')
    films=lecture(PROOF/'controle-films.json')
    if len(images['archives'])!=14 or len(films['archives'])!=8 or images['total']['zstd']!=28334 or films['total']['jpeg_decoded']!=49830:
        raise ValueError('Incomplete packages')
    preuve=lecture(PROOF/'separation.json')
    regions=lecture(PROOF/'editions.json')
    local=lecture(PROOF/'lecteur-eu.json')
    codes={'fr','en','it','de','es'}
    if (set(regions)!=codes or set(links:=liens['editions']['langues'])!=codes or len(links)!=5
        or set(preuve['complements'])!=codes or set(local['editions'])!=codes or not local['toutes_les_entrees_lues']):
        raise ValueError('Five editions expected')
    europ=lecture(PROOF/'europe.json')
    if (liens['build']['configurer.exe']['sha256']!=europ['configurateur'] or
        liens['build']['yokaiwatch3.exe']['sha256']!=europ['binaire'] or
        europ['textures']!=local['entrees_verifiees'] or set(europ['selection'])!=codes or
        set(europ['essais'])!=codes-{'en'} or set(europ['https_par_langue'])!=codes or
        europ['https']!=europ['https_par_langue']['en'] or
        any(x['langue']!=lg or x['configurateur']!=europ['configurateur'] or x['requetes_autres_langues']
            or x['fichiers_verifies']!=5 or len(x['requetes'])!=6 or x['octets']!=preuve['complements'][lg]['octets']
            for lg,x in europ['https_par_langue'].items())):
        raise ValueError('Incomplete testing of the versions delivered')
    commandes=lecture(PROOF/'instruments.json')
    affiche=lecture(PROOF/'avis.json')
    parcours=lecture(PROOF/'parcours.json')
    if (any(rapport['executable']!=europ['binaire'] for rapport in (commandes,affiche,parcours))
        or set(commandes['editions'])!=codes or set(affiche['editions'])!=codes
        or set(parcours['essais'])!={'plan','news','medallium','battle-start','faces','clic'}
        or any(affiche['editions'][lg]['pack']!=local['editions'][lg]['sha256_retouche'] or
               len(affiche['editions'][lg]['commandes'])!=7 or
               set(commandes['editions'][lg]['mesures'])!={'radar','recherche','yo_kai_pad','cadran'}
               for lg in codes)):
        raise ValueError('Commands or displays from another version')
    for lg in codes:
        r=regions[lg]
        d=local['editions'][lg]
        if (d['sources']!=r['images'] or d['specifiques']!=r['specifiques'] or d['ecarts_decodage'] or d['ecarts_retour_vulkan']
            or r['images']!=preuve['complements'][lg]['total_textures'] or r['communes']!=preuve['textures']):
            raise ValueError('Pack de langue incomplet '+lg)
    if (preuve['edition_dans_la_base'] or preuve['textures']!=26122 or preuve['ecarts_trames_comprimees']
        or preuve['entrees_recomposees']!=images['total']['zstd'] or len(preuve['communs'])!=32):
        raise ValueError('Uncle not verified')
    if digest(SRC/'config/Packs.txt')!=preuve['catalogue_sha256'] or digest(fournir('Outils/Catalogue-HD.txt'))!=preuve['catalogue_sha256']:
        raise ValueError('The private catalogue does not correspond to the base')
    for key,info in preuve['communs'].items():
        if not re.fullmatch(r'[a-z0-9_]+[.](?:yhd|yht|yhv|yvc)',key) or '_0103_' in key:raise ValueError(key)
        p='HD/Commun/'+key
        if fournir(p).stat().st_size!=info['octets']:raise ValueError(key)
        yield p
    if sum(t['entrees'] for t in preuve['communs'].values() if 'entrees' in t)!=26122:raise ValueError('Missing common texture')
    yield 'Outils/Catalogue-HD.txt'
    yield 'Fabrication.zip'
    yield 'INSTALLATION.txt'
    yield 'Guide.html'
    yield 'Documentation/RAPPORT.md'
    yield 'Documentation/RAPPORT.html'
    for k in FICHES:
        f='Documentation/'+k+'.json'
        reference=ROOT/'work/analyses' if k in ('extraction','mobiclip','icones') else PROOF
        if digest(fournir(f))!=digest(reference/(k+'.json')):raise ValueError('Pièce à réactualiser '+k)
        yield f
    for img in lecture(SRC/'scenarios/gallery.json'):
        if not re.fullmatch(r'[a-z0-9-]+',img['nom']): raise ValueError(img['nom'])
        yield 'Documentation/Images/'+img['nom']+'.png'
    for f in OUTILS:yield 'Outils/'+f

def catalogue():
    noms=sorted(liste(),key=str.lower)
    if len(set(map(str.lower,noms)))!=len(noms):raise ValueError('Repeated names')
    return {n:fournir(n) for n in noms}

def sommes(data):
    parsed={}
    for line in data.decode('ascii').splitlines():
        if not re.fullmatch(r'[a-f0-9]{64}  [a-zA-Z0-9._/-]+',line):raise ValueError(line)
        signature,name=line.split('  ')
        if name in parsed:raise ValueError(name)
        parsed[name]=signature
    return parsed

def manifeste(fichiers):
    entries=[]
    reference=lecture(PROOF/'separation.json')['communs']
    for n,p in fichiers.items():
        if p.stat().st_size>=500_000_000: print('SHA-256',n,flush=True)
        somme=digest(p)
        if n.startswith('HD/Commun/') and reference[p.name]['sha256']!=somme:raise ValueError('Fichier commun différent '+n)
        entries.append(somme+'  '+n+'\r\n')
    data=''.join(entries).encode('ascii')
    ecrire(DIST/MANIFESTE,data)
    return data

def ajouter(z,fichiers,connus,debit=0):
    for n,p in fichiers.items():
        size=p.stat().st_size
        item=zipfile.ZipInfo.from_file(p,DOSSIER+n)
        item.compress_type=zipfile.ZIP_STORED if p.suffix in ('.yhd','.yhv','.yvc','.yhp','.zip','.png') else zipfile.ZIP_DEFLATED
        sig=hashlib.sha256()
        if size>=500_000_000:print('Ajout',n,flush=True)
        with p.open('rb') as src,z.open(item,'w',force_zip64=size>=2**31-1) as out:
            while part:=src.read(CHUNK):
                instant=time.monotonic() if debit else 0
                out.write(part)
                sig.update(part)
                if debit:time.sleep(max(0,len(part)/(debit*2**20)-(time.monotonic()-instant)))
        if sig.hexdigest()!=connus[n]:raise ValueError('Source modifiée pendant la copie '+n)

def remplir(temp,fichiers,data):
    with zipfile.ZipFile(temp,'x',allowZip64=True) as z:
        ajouter(z,fichiers,sommes(data))
        z.writestr(DOSSIER+MANIFESTE,data,compress_type=zipfile.ZIP_DEFLATED)

def fichiers_communs():
    preuve=lecture(PROOF/'separation.json')
    if preuve['edition_dans_la_base'] or preuve['textures']!=26122 or len(preuve['communs'])!=32:
        raise ValueError('Incomplete reference base')
    fichiers={}
    connus={}
    for n,entree in sorted(preuve['communs'].items()):
        if not re.fullmatch(r'[a-z0-9_]+[.](?:yhd|yht|yhv|yvc)',n) or '_0103_' in n:raise ValueError(n)
        nom='HD/Commun/'+n
        src=fournir(nom)
        if src.stat().st_size!=entree['octets']:raise ValueError(src)
        fichiers[nom]=src
        connus[nom]=entree['sha256']
    return fichiers,connus

def preparer(dest,debit=0):
    # Write the fixed data during testing, once only.
    # No existing archive, profile or language pack are open.
    dest=dest.resolve()
    if dest.suffix.lower()!='.zip' or dest.is_relative_to(DIST.resolve()):raise ValueError(dest)
    if dest.exists() or dest.with_suffix('.zip.sha256').exists():raise FileExistsError(dest)
    dest.parent.mkdir(parents=True,exist_ok=True)
    part=dest.with_suffix('.zip.'+str(time.time_ns())+'.part')
    sources,connus=fichiers_communs()
    if shutil.disk_usage(dest.parent).free<sum(p.stat().st_size for p in sources.values())+3*2**30:
        raise OSError('Volume de destination trop petit.')
    debut=time.monotonic()
    with zipfile.ZipFile(part,'x',allowZip64=True) as z:
        ajouter(z,sources,connus,debit)
    st=part.stat()
    preuve=dict(sortie=str(dest),partie=part.name,volume=st.st_dev,numero=st.st_ino,
                octets=st.st_size,instant=st.st_mtime_ns,sources=connus,secondes=round(time.monotonic()-debut,2))
    if not preuve['numero']:raise ValueError('Identity of temporary file unavailable')
    ecrire(PROOF/'preparation-zip.json',json.dumps(preuve,indent=2,ensure_ascii=False))
    print(len(sources),'fichiers du socle vérifiés en écriture dans',part.name,st.st_size,'octets',flush=True)

def achever(dest,fichiers,data):
    # Continue only the working file created by preparing() for this
    # destination. The full content is reread before the first name in .zip.
    info=lecture(PROOF/'preparation-zip.json')
    if info['sortie']!=str(dest) or not re.fullmatch(re.escape(dest.name)+r'\.\d{15,22}\.part',info['partie']):
        raise ValueError('Draft reserved for another archive')
    part=dest.parent/info['partie']
    meta=part.stat(follow_symlinks=False)
    if (part.is_symlink() or part.is_junction() or not part.is_file() or part.resolve()!=part or
        not meta.st_ino or meta.st_nlink!=1 or
        (meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns)!=(info['volume'],info['numero'],info['octets'],info['instant'])):
        raise ValueError('Work file has changed')
    sources,empreintes=fichiers_communs()
    connus=sommes(data)
    if info['sources']!=empreintes or {n:connus[n] for n in sources}!=empreintes:
        raise ValueError('Socle modified since preparation')
    with zipfile.ZipFile(part,'r') as z:
        if z.namelist()!=[DOSSIER+n for n in sources] or z.comment or any(
            z.getinfo(DOSSIER+n).file_size!=p.stat().st_size for n,p in sources.items()):
            raise ValueError('Table of files in the altered base')
    reste={n:p for n,p in fichiers.items() if n not in sources}
    if any(n.startswith('HD/') for n in reste):raise ValueError('Language specific resource outside the base')
    if shutil.disk_usage(dest.parent).free<sum(p.stat().st_size for p in reste.values())+1024**3:
        raise OSError('Insufficient space for other files')
    with zipfile.ZipFile(part,'a',allowZip64=True) as z:
        ajouter(z,reste,connus)
        z.writestr(DOSSIER+MANIFESTE,data,compress_type=zipfile.ZIP_DEFLATED)
    return part,info['secondes']

def controle(path,fichiers):
    data=(DIST/MANIFESTE).read_bytes()
    sig=sommes(data)
    if set(sig)!=set(fichiers):raise ValueError('Incomplete local inventory')
    total=0
    with zipfile.ZipFile(path,'r') as z:
        attendus={DOSSIER+n for n in fichiers}|{DOSSIER+MANIFESTE}
        if len(z.infolist())!=len(attendus) or set(z.namelist())!=attendus:
            raise ValueError('Liste de livraison incorrecte')
        if z.read(DOSSIER+MANIFESTE)!=data:raise ValueError('Different checklist')
        for n,p in fichiers.items():
            member=DOSSIER+n
            if z.getinfo(member).file_size!=p.stat().st_size:raise ValueError(n)
            if p.stat().st_size>=500_000_000:print('CRC et SHA-256',n,flush=True)
            with z.open(member) as f:
                # Reading through EOF triggers the CRC check in addition to the manifest match.
                if hashlib.file_digest(f,'sha256').hexdigest()!=sig[n]:raise ValueError(n)
            total+=p.stat().st_size
    return dict(fichiers=len(fichiers)+1,verification='CRC32 et SHA-256, lecture complète du ZIP64',
                taille_deployee=total+len(data),taille_zip=path.stat().st_size,sha256=digest(path))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sortie',type=Path,help='Nouveau fichier ZIP, sans écrasement')
    parser.add_argument('--controle',type=Path,help='Relire le ZIP déjà créé')
    parser.add_argument('--inventaire',action='store_true',help='Préparer uniquement la liste de contrôle')
    parser.add_argument('--preparer',type=Path,help='Écrire seulement le socle dans un nouveau fichier de work')
    parser.add_argument('--reprendre',action='store_true',help='Avec --sortie, terminer le socle préparé pour cette destination')
    parser.add_argument('--debit',type=int,default=0,help='Limiter la préparation à ce débit en Mio par seconde')
    a=parser.parse_args()
    if sum(bool(x) for x in [a.sortie,a.controle,a.inventaire,a.preparer])!=1:parser.error('Choisir exactement une opération')
    if a.reprendre and not a.sortie:parser.error('--reprendre nécessite --sortie')
    if a.debit<0 or a.debit and not a.preparer:parser.error('Débit de préparation invalide')
    if a.preparer:return preparer(a.preparer,a.debit)
    debut=time.monotonic()
    fichiers=catalogue()
    if a.inventaire:
        manifeste(fichiers)
        print(len(fichiers),'fichiers du jeu indexés hors profils et cartouche.')
        return
    path=(a.sortie or a.controle).resolve()
    if path.suffix.lower()!='.zip' or path.is_relative_to(DIST.resolve()):raise ValueError(path)
    part=path.with_suffix('.zip.'+str(time.time_ns())+'.part')
    check=path.with_suffix(path.suffix+'.sha256')
    preparation=0
    if a.sortie:
        if path.exists() or part.exists() or check.exists():raise FileExistsError(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        size=sum(p.stat().st_size for p in fichiers.values())
        if not a.reprendre and shutil.disk_usage(path.parent).free<size+3*2**30:raise OSError('Volume de destination trop petit.')
        data=manifeste(fichiers)
        if a.reprendre:part,preparation=achever(path,fichiers,data)
        else:remplir(part,fichiers,data)
        report=controle(part,fichiers)
        if path.exists():raise FileExistsError(path)
        part.rename(path)
        with check.open('x',encoding='ascii',newline='\n') as f:f.write(report['sha256']+'  '+path.name+'\n')
    else:
        report=controle(path,fichiers)
        if check.read_text('ascii').strip()!=report['sha256']+'  '+path.name:raise ValueError('Improper IPZ footprint')
    report.update(fichier=path.name,secondes=round(time.monotonic()-debut+preparation,2))
    print(report,flush=True)
    ecrire(PROOF/'archive.json',json.dumps(report,indent=2,ensure_ascii=False))

if __name__=='__main__':main()
