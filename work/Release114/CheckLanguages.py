"""Check the menu texture IDs against the five local cartridge indexes."""
from pathlib import Path
import re
import struct

work = Path(__file__).resolve().parents[1]
src = work / 'BlastersOnline'
engine = (Path(__file__).parent / 'Kit/Engine.exe').read_bytes()
ids = (src / 'NetworkAtlas.h').read_text(encoding='utf-8')
for lang in ['en', 'fr', 'de', 'it', 'es']:
    local = work / 'langues' / lang
    catalog = (work if lang == 'en' else local) / 'analyses/textures.tsv'
    filename = f'data/menu/mm_cmmu_d00_{lang}.xa/003.xi'
    names = [line.split('\t')[0] for line in catalog.read_text(encoding='utf-8').splitlines() if line.endswith('\t' + filename)]
    if len(names) != 1:
        raise ValueError((lang, names))
    mapping = dict(line.split('\t')[1:] for line in (local / 'identifiants.tsv').read_text().splitlines())
    atlas = mapping[names[0]]
    if not re.search(r'case 0x' + atlas + 'ULL:', ids):
        raise ValueError((lang, atlas))
    for value in (atlas, 'ff5c875bd08dfb5a', 'bd7d5af9df9c9369', '064c29f164d7f675', 'aba6add3340884c1'):
        if value not in mapping.values() or struct.pack('<Q', int(value, 16)) not in engine:
            raise ValueError((lang, value))
    print(lang, atlas, 'network, camp, buttons, dialog OK')

