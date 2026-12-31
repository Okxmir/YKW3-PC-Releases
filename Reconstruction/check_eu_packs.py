"""Vulkan checks the common base, five resource lists and physical readings."""
from editions import *
from signs import FILE,load_patch,apply_patch
from check_locations import entries
from test_folders import emplacement
from deliver import ecrire,digest,PROOF,BUILD
from install_language import catalogue
from concurrent.futures import ThreadPoolExecutor
from check_textures import reference,HEADER,valider_chargements
import subprocess,argparse

def plan(folder):
    db={}
    for fn in sorted(folder.glob('*.yhd')):
        with fn.open('rb') as f:
            for r in entries(f):
                key=r[:4]
                if key in db:raise ValueError((fn,key))
                db[key]=(fn,r[:5],r[5],r[6])
    return db
def controler(base,code,common,full,workers=3):
    start=time.monotonic()
    source=index(code)
    loc=SPLIT/'Langues'/code
    part=plan(loc)
    if common.keys()&part.keys() or common.keys()|part.keys()!=source.keys():raise ValueError('Inventaire de '+code)
    db={**common,**part}
    patch=load_patch(loc/FILE)
    if not patch or set(patch)-{k for _,k,_,_ in db.values()}:raise ValueError('Unidentified Atlas')
    # Recompute every GPU hash from this edition's own tile stream. The
    # stored inventory deliberately includes no invented fallback aliases.
    with (carte(code)/'tuiles.bin').open('rb') as t:
        for k,r in source.items():
            f,key,_,_=db[k]
            if orienter(t,r)!=r['gpu'] or tx.choose(r)[0]!=key[-1]:raise ValueError((code,k))
    rows=[row for k,row in db.items() if full or k in part or row[1] in patch]
    required=Counter({'Traduction.yhd':len(part)})
    if len([r for r in rows if r[0].name=='Traduction.yhd'])!=len(part):raise ValueError(required)
    print(code, len(source),'sources contrôlées.',len(rows),'transferts complets dont',len(part),'de la langue.',flush=True)
    env={**os.environ,'YKW3_TEST_DATA':str(base),'YKW3_TEST_PACK':str(SPLIT)}
    if code!='en':env['YKW3_TEST_EDITION']=str(CODES.index(code))
    else:env.pop('YKW3_TEST_EDITION',None)
    base.mkdir(exist_ok=False)
    with (base/'requete.bin').open('xb') as f:
        for _,k,_,_ in rows:f.write(HEADER.pack(*k))
    crcs=[]
    total=0
    with (base/'controle.log').open('xb') as log:
        proc=subprocess.Popen([BUILD/'controletex.exe'],cwd=BUILD,stdin=subprocess.PIPE,stdout=log,stderr=log,
                              env=env,bufsize=2**20,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with proc.stdin,ThreadPoolExecutor(workers) as pool:
                depth=2*workers
                work={i:pool.submit(reference,row,patch) for i,row in enumerate(rows[:depth])}
                for i,(path,k,_,_) in enumerate(rows):
                    pixels,crc=work.pop(i).result()
                    if i+depth<len(rows):work[i+depth]=pool.submit(reference,rows[i+depth],patch)
                    crcs.append((*k,crc))
                    size=pixels.nbytes
                    if proc.stdin.write(memoryview(pixels).cast('B'))!=size:raise IOError('Incomplete Writing')
                    total+=size
                    if (i+1)%2000==0:print(code,path.name,i+1,round(total/2**30,2),'Gio transférés',flush=True)
        finally:result=proc.wait(timeout=90)
    logs=(base/'controle.log').read_text('utf8',errors='replace')
    if result or f'packs: edition={code} commun=32 locale=2' not in logs or f'texturesHD={len(rows)} ' not in logs or 'erreurs=0' not in logs:
        raise RuntimeError(logs[-700:])
    if code=='en':
        valider_chargements(logs,patch)
        for kind,name in (('medallium','legendes'),('relay','services')):
            expected=json.loads((PROOF/'lecteur-textures.json').read_text('utf8'))['legendes_'+kind]['crc32_apres_composition_et_transfert']
            if f'{name}_gpu={expected}' not in logs:raise ValueError((code,kind))
    else:
        listed=sorted((int(k,16),int(n)) for k,n in re.findall(r'lettrage: image=([0-9a-f]{16}) zones=(\d+)',logs))
        if listed!=sorted((k[0],len(p)) for k,p in patch.items()):raise ValueError((code,'Couverture des atlas'))
    with (base/'verification.tsv').open() as f:
        for a,b in zip(crcs,csv.DictReader(f,delimiter='\t'),strict=True):
            if a!=(int(b['hash'],16),int(b['w']),int(b['h']),int(b['fmt']),int(b['facteur']),int(b['crc32'])):
                raise ValueError((a,b))
    driver,gpu=re.search(r'pilote=(\S+) adaptateur=([^\r\n]+)',logs).groups()
    obj=dict(edition=code,sources=len(source),communes=len(common),specifiques=len(part),lectures_gpu=len(rows),
             pilote=driver,carte=gpu,atlas=len(patch),zones=sum(map(len,patch.values())),octets_rgba=total,
             ecarts_decodage=0,ecarts_retour_vulkan=0,rejets_conformes=3*len(rows),
             sha256_retouche=digest(loc/FILE),secondes=round(time.monotonic()-start,2))
    if full and len(rows)!=len(source):raise ValueError(code)
    ecrire(base/'bilan.json',json.dumps(obj,indent=2,ensure_ascii=False))
    print(code,obj,flush=True)
    return obj

def verification(prefixe,codes,taches,integral):
    common=plan(SPLIT/'Commun')
    if len(common)!=26122:raise ValueError('Inventaire commun')
    result={}
    for lg in codes:
        if lg not in CODES:raise ValueError(lg)
        result[lg]=controler(emplacement(prefixe+lg,True),lg,common,integral or lg=='en',taches)
    if set(codes)==set(CODES):
        total=len(common)+sum(r['specifiques'] for r in result.values())
        ecrire(PROOF/'lecteur-eu.json',json.dumps(dict(editions=result,entrees_verifiees=total,
             textures_communes=len(common),toutes_les_entrees_lues=True,chaque_edition_integrale=integral),indent=2,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('prefixe')
    p.add_argument('codes',nargs='*')
    p.add_argument('--taches',type=int,default=3,choices=range(1,9))
    p.add_argument('--integral',action='store_true',help='Répéter aussi les lectures identiques du socle pour chaque langue')
    a=p.parse_args()
    verification(a.prefixe,a.codes or CODES,a.taches,a.integral)
