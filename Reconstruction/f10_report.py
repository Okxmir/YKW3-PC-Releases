"""Crosses GPU requests with actual loadings and F10 files."""
from addons import catalog,analyse,PORTABLE
from pathlib import Path
from collections import Counter
import argparse, json, re
ROOT=Path(__file__).resolve().parents[1]
from test_folders import emplacement
def audit(name,known):
    d=emplacement(name)
    p=d/'profil'
    log=(d/'jeu.log').read_text('utf8',errors='replace')
    refs=set()
    transfers=0
    for line in (p/'textures.log').read_text('utf8').splitlines():
        time,addr,digest,w,h,fmt,filt=line.split()
        k=int(digest,16),int(w),int(h),int(fmt)
        refs.add(k)
        if k not in known and k[3]==1 and k[1]==512 and k[2] in (256,512):
            transfers+=1
    movies=Counter()
    loaded=Counter()
    img=set()
    for line in (p/'chargement.tsv').read_text('utf8').splitlines():
        values=line.split('\t')
        if values[0]=='film':movies[values[1]]+=1
        if values[0]=='image':
            loaded[values[1]]+=1
            img.add((int(values[2],16),int(values[3]),int(values[4])))
    added={(int(h,16),int(w),int(t)) for h,w,t in re.findall(r'complement: (\w+) (\d+)x(\d+)',log)}
    # Each successful movie() upload increments videosHD once. One upload
    # can fetch two planes, so the individual JPEG fetches can be higher.
    recorded=re.findall(r'videosHD=(\d+)',log)
    confirmed=int(recorded[-1]) if recorded else 0
    complete=transfers==confirmed and bool(movies) and confirmed<=sum(movies.values())<=2*confirmed
    status=Counter()
    other=[]
    for key in sorted(refs):
        tag,w,h,fmt=key
        if key in known:
            category,scale=known[key]
            if (tag,w*scale,h*scale) in img:state='image HD chargee'
            elif (tag,w*scale,h*scale) in added:state='complement PNG charge'
            else:state='a verifier'
        elif key==(0xd97acb5d1396d71f,8,8,1):state='palette 8x8'
        elif fmt==1 and w==512 and h in (256,512) and complete:state='surface RGB8 des transferts video'
        else:state='a verifier'
        status[state]+=1
        if state=='a verifier':other.append(f'{tag:016x}_{w}x{h}_f{fmt}')
    dumped=analyse(p/'dump/textures/yw3',known)
    return dict(essai=name,demandes_distinctes=len(refs),classes=status,transferts=loaded,
                films=movies,rgb8_hors_catalogue=transfers,transferts_video_confirmes=confirmed,
                png_charge=len(added),F10=Counter(r['etat'] for r in dumped),
                a_verifier=other),refs,img

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('essais',nargs='+')
    a.add_argument('--sortie',type=Path)
    a.add_argument('--campagne',nargs='+',default=[],help='Parcours à compter séparément pour le programme installé')
    opt=a.parse_args()
    names=opt.essais+opt.campagne
    if len(set(names))!=len(names):raise ValueError('Repeated test')
    known=catalog(PORTABLE/'HD')
    if opt.campagne:
        installed=json.loads((ROOT/'rapports/liaison.json').read_text('utf8'))['build']['yokaiwatch3.exe']['sha256']
    current_refs=set()
    current_images=set()
    current_count=0
    all_refs=set()
    all_images=set()
    entries=[]
    for name in names:
        row,refs,imgs=audit(name,known)
        row['campagne']=name in opt.campagne
        if row['campagne']:
            data=json.loads((emplacement(name)/'mesures.json').read_text('utf8'))
            p=data['params']
            if data['sha256']!=installed or data['exit']!=0 or not p.get('scenario') or not p.get('f10') or p.get('vanille'):
                raise ValueError('Essai non comparable '+name)
            if not refs or not imgs:raise ValueError('Relevé absent '+name)
            if row['rgb8_hors_catalogue']!=row['transferts_video_confirmes'] or row['a_verifier']:
                raise ValueError('Données de texture à contrôler '+name)
            current_refs.update(refs)
            current_images.update(imgs)
            current_count+=len(row['a_verifier'])
        entries.append(row)
        all_refs.update(refs)
        all_images.update(imgs)
        print(name,dict(row['classes']),row['a_verifier'][:4])
    result=dict(capacite=len(known),sources_statiques_rencontrees=len(all_refs&known.keys()),
                images_indexees_effectivement_lues=len(all_images),essais=entries)
    print(result['sources_statiques_rencontrees'],len(all_images),'sur',len(known))
    if opt.campagne:
        n=len(current_refs&known.keys())
        result['campagne']=dict(sha256=installed,essais=opt.campagne,sources_statiques_rencontrees=n,
                                images_indexees_effectivement_lues=len(current_images),a_verifier=current_count)
        print('Campagne',len(opt.campagne),'essais,',n,'textures,',current_count,'à vérifier')
    if opt.sortie:
        with opt.sortie.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
