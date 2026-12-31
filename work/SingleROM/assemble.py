from pathlib import Path
import shutil,re,hashlib,os,json,ast
base=Path.cwd()
top=base/'work'/'SingleROM'
out=top/'Kit'
out.mkdir(exist_ok=True)
work=out/'Builder'
work.mkdir(exist_ok=True)
def write(p,b):
 if isinstance(b,str):b=b.encode('utf8')
 if p.exists():
  prev=p.read_bytes()
  if prev==b:return
  save=top/'revisions'/hashlib.sha256(prev).hexdigest()[:20]/p.name
  save.parent.mkdir(exist_ok=True,parents=True)
  if not save.exists():save.write_bytes(prev)
 p.write_bytes(b)
def source(s):return (base/'Reconstruction'/(s+'.py')).read_text('utf8')
names=dict(codec='codec',inventaire='scan',extraire='unpack',ia='enhance',typographie='coverage',textures='textures',expressions='portraits',lieux='places',fidelite='details',controle_lieux='sheets',instruments='instruments',navigation='navigation',reechantillonnage='interpolation',avis_original='wanted',editions='cartridges',inscriptions='signs',affichage_hd='panels',lettres='letters',pictos='icons',bulles='dialogs',applications='apps',equipiers='team',techniques='skills',victoire='victory',devises='money',resultats='scores',libelles_eu='terms',decors_eu='localized',dessin='drawing',estampes='stamps',enseignes='overlays',films='streams',cinematiques='movies',chronologie='timeline')
def mod(n,t):
 names2={a:b for a,b in names.items() if a!=b}
 import io,tokenize
 toks=[]
 for tok in tokenize.generate_tokens(io.StringIO(t).readline):
  if tok.type==tokenize.NAME and tok.string in names2:
   tok=tok._replace(string=names2[tok.string])
  toks.append(tok)
 t=tokenize.untokenize(toks)
 t=t.replace("tuiles.bin","tiles.bin").replace("liens.tsv","links.tsv").replace("polices.yhd","Fonts.yhd").replace("fidelity.txt","details.txt").replace('locations.json','places.json').replace('scenarios/','')
 t=t.replace("index-erreurs.json","scan-errors.json").replace("extraction-erreurs.json","unpack-errors.json").replace("traitements","processing")
 ast.parse(t)
 write(work/(names[n]+'.py'),t)
write(work/'codec.dll',(base/'work/build/codec.dll').read_bytes())
t=source('codec')
mod('codec',t[:t.index('ROOT =')]+"""import os
ROOT=Path(__file__).resolve().parents[1]
WORK=Path(os.environ['Y3_WORK'])
BUILD=Path(__file__).resolve().parent
EXTRACT=WORK/'Source'/'romfs'
ANALYSIS=WORK/'Index'

"""+t[t.index('dll ='):])
for n in ('inventaire','extraire'):mod(n,source(n))
def core():
 write(work/'details.txt',(base/'Reconstruction/fidelity.txt').read_bytes())
 write(work/'places.json',(base/'Reconstruction/scenarios/locations.json').read_bytes())
 t=source('ia').split('def benchmark')[0]
 t=t[:t.index('MODEL=')]+"import os\nMODEL=Path(os.environ['Y3_MODEL'])\n"+t[t.index('DIGEST='):]
 t=t.replace("if not torch.cuda.is_available():\n        raise RuntimeError('Le traitement CUDA nécessite une carte NVIDIA et la version CUDA de PyTorch.')","if not torch.cuda.is_available():\n        torch.set_num_threads(max(1,min(10,(os.cpu_count() or 4)-1)))\n        return torch.device('cpu')").replace('torch.cuda.get_device_name(0)',"(torch.cuda.get_device_name(0) if self.dev.type=='cuda' else 'CPU')")
 mod('ia',t)
 for n in ('typographie','lieux','fidelite','instruments','navigation','reechantillonnage','avis_original','inscriptions','affichage_hd','lettres','pictos','bulles','applications','equipiers','techniques','victoire','devises','resultats','libelles_eu','decors_eu','dessin','estampes'):
  s=source(n)
  if n=='applications':s=re.sub(r'\bicons\b','icon_sheet',s)
  if n=='avis_original':s=s.replace("nom='data/menu/mm_top_d00_'","lg=__import__('os').environ['Y3_LANGUAGE']\n    nom='data/menu/mm_top_d00_'",1)
  mod(n,s)
 mod('expressions',source('expressions').split('def pilote(')[0])
 mod('textures',source('textures').split('def enhance(')[0].replace('from test_folders import emplacement',''))
 t=source('editions')
 mod('editions',t[:t.index('from cartouches import')]+"""
def carte(lg):
    if lg!=os.environ['Y3_LANGUAGE']:raise ValueError('Wrong cartridge '+lg)
    return WORK
"""+t[t.index('def brut('):t.index('def indexer()')].replace("analyses/","Index/"))
 t=source('controle_lieux')
 mod('controle_lieux',t[:t.index('def appliquer(')].replace("from deliver import digest,ecrire,WORK,PROOF",""))
 t=source('enseignes')
 mod('enseignes',t[:t.index('def make(')].replace("from deliver import ecrire,digest,PROOF",""))
core()
def media():
 s=source('films')
 s=s[:s.index('def probe')]+s[s.index('def frames'):s.index('def scan')];s=s.replace("cmd=['ffmpeg',","cmd=[__import__('os').environ['Y3_FFMPEG'],")
 s=s.replace("stdout=subprocess.PIPE,bufsize","stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,bufsize")
 mod('films',s)
 s=source('cinematiques').split("if __name__")[0]
 s=s.replace("25*2**30","4*2**30").replace("24*2**30","2*2**30").replace('images/s','frames/s').replace('Mio','MiB').replace("déjà présent","ready").replace("terminé","complete")
 mod('cinematiques',s)
 mod('chronologie',source('chronologie').split("if __name__")[0])
media()
