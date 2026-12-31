from pathlib import Path
src=Path('../Release123/Kit/Builder/enhance.py').read_text(encoding='utf8')
start=src.index('from pathlib import')
head=src[:start]
head=head.replace('sur la RTX','sur CPU, CUDA ou Radeon')
src=src[start:]
worker=Path('worker.src').read_text(encoding='utf-8-sig')
host=Path('host.src').read_text(encoding='utf-8-sig')
methods=Path('methods.src').read_text(encoding='utf-8-sig')
src=src.replace('from pathlib import Path\nimport hashlib, time','import time').replace('\nimport os\n','\n')
src=src.replace("DIGEST='548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d'","DIGEST=_DIGEST")
src=src.replace('class Anime:',host+'\nclass Anime:')
src=src.replace('    @torch.inference_mode()\n    def model(self,x):\n',methods.rstrip()+'\n')
for dest in ['Kit','Lab']:
 p=Path(dest)/'Builder/enhance.py'
 p.write_text(head+worker+'\n'+src,encoding='utf8')

base=Path('Kit/Builder/bootstrap.py').read_text(encoding='utf8')
fragment=Path('AmdSetup.src').read_text(encoding='utf-8-sig')
base=base[:base.index('# DirectML uses DXGI')]+fragment.strip()+'\n\n'+base[base.index('def setup('):]
for dest in ['Kit','Lab']:
 (Path(dest)/'Builder/bootstrap.py').write_text(base,encoding='utf8')

