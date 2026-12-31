"""Checks all JPEG HD specific game decoders by the native player. Each raw key must lead to its own .yvc file and corresponding position in the reference stream. Variations are tested out of order to prevent a time marker from masking an incorrect association."""
import argparse,json,os,subprocess,struct,csv,re,time
from pathlib import Path
from test_folders import emplacement
from codec import WORK,ROOT,BUILD,ANALYSIS,tex_hash
from check_movies import HEADER,keys,calib
from game_movies import variantes_hd
from deliver import DIST,ecrire,PROOF,digest

def control(nom,calibrer):
    if not re.fullmatch('[a-zA-Z0-9_-]+',nom):raise ValueError(nom)
    folder=emplacement(nom,True)
    folder.mkdir()
    t0=time.monotonic()
    report=json.loads((PROOF/'etalonnage.json').read_text('utf8'))
    movies=json.loads((ANALYSIS/'mobiclip.json').read_text())
    indices={n:keys(n,v['height'])for n,v in movies.items()}
    table=variantes_hd(indices)
    if len(table)!=report['surfaces_directes'] or not table:raise ValueError('Inventory of variants')
    actual={}
    for name,r in report['films'].items():
        if not r['variantes']:continue
        if digest(DIST/'HD'/(name+'.yvc'))!=r['pack']['sha256']:raise ValueError(name)
        path=emplacement(r['essai'])/'profil/decodage.yuv'
        with path.open('rb') as f:
            while tag:=f.read(4):
                if len(tag)!=4:raise ValueError('Truncated marker')
                buf=f.read(144000)
                if len(buf)!=144000:raise ValueError('Truncated surface')
                k=tuple(int(tex_hash(p),16) for p in (buf[:96000],buf[96000:120000],buf[120000:]))
                actual[k]=buf
    ordered=sorted(table,key=lambda k:table[k][0])
    env=dict(os.environ,YKW3_TEST_DATA=str(folder),YKW3_TEST_PACK=str(DIST/'HD'))
    with (folder/'controle.log').open('wb') as log:
        proc=subprocess.Popen([BUILD/'controlemov.exe'],cwd=BUILD,stdin=subprocess.PIPE,stdout=log,stderr=log,
                              env=env,bufsize=2**20,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            with proc.stdin:
                send=proc.stdin.write
                control=calib(calibrer,send)
                for i,item in enumerate(ordered):
                    filename,j,plane=item
                    if plane!=0:raise ValueError('The independent test awaits mono-screen variants')
                    mov=list(movies).index(Path(filename).stem)
                    send(HEADER.pack(mov,j,240,8*(i%2),0))
                    send(actual[table[item][0]])
        finally:
            code=proc.wait(timeout=45)
            if code:raise RuntimeError((folder/'controle.log').read_text('utf8',errors='replace')[-600:])
    observed=[]
    with (folder/'chargement.tsv').open('r',encoding='utf8') as f:
        for typ,path,ID,part in csv.reader(f,delimiter='\t'):
            if typ!='film':raise ValueError(typ)
            observed.append((path,int(ID),int(part)))
    seq=[tuple(map(int,l.split())) for l in (folder/'cinema.tsv').read_text('ascii').splitlines()]
    if observed!=ordered or len(seq)!=len(table):raise ValueError('Reading out of order variants')
    for item,q in zip(ordered,seq,strict=True):
        if q[2:4]!=(1,2) or (q[5:8],q[8:11])!=table[item]:raise ValueError(item)
    result=dict(essai=nom,controle="Les plans bruts du jeu ont été réinjectés dans un ordre indépendant. Vérification des clés YUV, de la position de référence et du fichier YVC effectivement lu pour chaque surface.",
                vues=len(seq),transferts=len(observed),differences=0,coefficients=control,
                secondes=round(time.monotonic()-t0,1))
    ecrire(folder/'controle.json',json.dumps(result,ensure_ascii=False,indent=2))
    ecrire(PROOF/'lecteur-variantes.json',json.dumps(result,ensure_ascii=False,indent=2))
    print(result)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('nom')
    p.add_argument('--calibrer')
    a=p.parse_args()
    control(a.nom,a.calibrer)
