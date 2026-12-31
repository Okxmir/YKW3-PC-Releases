from language_roles import *
import struct
from deliver import digest,ecrire,PROOF
from check_languages import partitions
from localized_movies import titre
def controler(roms=None):
    if roms is None:roms=reperer()
    if set(roms)!=set(ED):raise ValueError('The five editions are necessary for this survey.')
    ref=carte('en')/'extrait/romfs'
    def compter(arc):
        rows=[s.split('\t') for s in (d/'analyses'/(arc+'.tsv')).read_text('utf8').splitlines()]
        ans=Counter()
        for name,offset,size in rows:
            if name.startswith('data/txt/ev/') and name.endswith('.cfg.bin'):
                with (d/'extrait/romfs'/arc).open('rb') as f:
                    f.seek(int(offset))
                    _,off,n,count=struct.unpack('<4I',f.read(16))
                    if off+n>int(size) or n==0 or count==0:raise ValueError(name)
                ans.update(fichiers=1,octets=n,entrees=count)
        return dict(ans)
    out={}
    common=commun()
    for lg,(product,pid,locale) in ED.items():
        d=carte(lg)
        rom=roms[lg]
        i,code,names=next(partitions(rom))
        archive='yw_lg_'+lg+'.fa'
        sound='yw_sound_'+lg+'.bcsar'
        if i!=0 or code!='CTR-P-'+product or archive not in names or sound not in names:
            raise ValueError('Ressources locales '+code)
        n=sum(n.endswith('_'+lg+'.dspadpcm.bcstm') for n in names)
        if n!=3029:raise ValueError((lg,n))
        if digest(d/'extrait/romfs/yw_a.fa')!=digest(ref/'yw_a.fa'):raise ValueError('Different base')
        before=(d/'original.txt').read_text('utf-8-sig').split()[0].lower() if lg!='en' else 'a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994'
        if digest(rom)!=before:raise ValueError('La cartouche ne correspond plus '+lg)
        data=index(lg)
        scenes=compter(archive)
        use=carte(lg)/'analyses'
        film=json.loads((use/'mobiclip.json').read_text('utf8'))[titre(lg)]
        result=dict(produit=product,id='%016x'%pid,langue_systeme=locale,sha256=before,
            fichiers=len(names),dialogues=archive,scenes=scenes,sons=sound,pistes_marquees=n,
            images=len(data),communes=len(common),specifiques=len(data)-len(common),
            ouverture=titre(lg),trames=film['frames'],code_sha256=digest(d/'extrait/code.bin'))
        print(lg,result,flush=True)
        out[lg]=result
    if len(set(d['sha256'] for d in out.values()))!=len(out):raise ValueError('Cartridges')
    ecrire(PROOF/'editions.json',json.dumps(out,ensure_ascii=False,indent=2))
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--editions',type=Path,default=ROOT)
    controler(reperer(p.parse_args().editions))
