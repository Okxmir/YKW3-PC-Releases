"""Compare independent measurements made on two complete sets of packs."""
import argparse,csv,json,statistics,collections
from pathlib import Path
from fidelity import choix
from deliver import ecrire,PROOF

def relire(folder):
    with (folder/'comparaisons.tsv').open('r',encoding='utf8') as src:
        lignes=list(csv.DictReader(src,delimiter='\t'))
    # Two lossless 8x8 surfaces share a hash and dimensions but have
    # distinct I8 and A8 formats. Count both in the global measurements.
    par_cle={}
    for r in lignes:
        key=(r['gpu'],int(r['w']),int(r['h']))
        if key in par_cle:
            if key!=('1d5a7c3d33f8bb50',8,8) or par_cle[key]!=r:raise ValueError(key)
            key+=('second format',)
        par_cle[key]=r
    if len(par_cle)!=len(lignes) or len(lignes)!=28334:raise ValueError('Unexpected discount')
    return par_cle

def profil(lignes):
    def stats(cle):
        v=[float(r[cle]) for r in lignes if r[cle]]
        if not v:return None
        return dict(n=len(v),moyenne=round(statistics.mean(v),6),mediane=round(statistics.median(v),6))
    return dict(n=len(lignes),alpha=stats('alpha_mae'),variation_couverture=stats('variation_couverture'),
        rgb=stats('rgb_mae'),contraste_bords=stats('bords'),
        forts_ecarts=sum(int(r['pixels_ecart_48']) for r in lignes),
        visibles=sum(int(r['visible']) for r in lignes))

def comparer(a,b):
    premier=relire(a)
    dernier=relire(b)
    c=choix()
    if premier.keys()!=dernier.keys() or c.keys()-dernier.keys():raise ValueError("Inputs don't match")
    def paire(keys):
        return {k:profil([p[i] for i in keys]) for k,p in [('avant',premier),('apres',dernier)]}
    groupes={'ensemble':paire(list(dernier)),'retouches':paire(list(c))}
    for v,k in [(1,'couverture'),(2,'traits'),(4,'points')]:
        groupes[k]=paire([i for i in c if c[i]&v])
    labels={row[1] for row in json.loads((Path(__file__).parent/'scenarios/locations.json').read_text('utf8'))}
    places=[key for key in dernier if key[0] in labels]
    if len(places)!=46:raise ValueError('Names of cards')
    groupes['cartes_lettrees']=paire(places)
    groupes['hors_cartes_lettrees']=paire([key for key in dernier if key[0] not in labels])
    par_cat={cat:sum(1 for i in c if dernier[i]['categorie']==cat) for cat in sorted(set(r['categorie'] for r in dernier.values()))}
    return dict(groupes=groupes,retouches_par_categorie=par_cat)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('avant',type=Path)
    p.add_argument('apres',type=Path)
    p.add_argument('--sortie',type=Path,default=PROOF/'fidelite.json')
    a=p.parse_args()
    res=comparer(a.avant,a.apres)
    ecrire(a.sortie,json.dumps(res,ensure_ascii=False,indent=2))
    for k,g in res['groupes'].items():
        print(k,g['avant']['n'],'couverture / erreur RVB / contraste / gros écarts')
        for name,o in g.items():
            print(name,*[(o[x] or {}).get('moyenne',0) for x in ('variation_couverture','rgb','contraste_bords')],o['forts_ecarts'])
