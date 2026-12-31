"""Code variants are identified prior to the construction of the texture decoder."""
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
# Launcher order, editing code, 3DS system language (different from internal codes Level-5)
ED={'en':('ALZP',0x00040000001D6800,1),'fr':('ALZF',0x00040000001D6900,2),
    'de':('ALZD',0x00040000001D6A00,3),'it':('ALZI',0x00040000001D6B00,4),'es':('ALZS',0x00040000001D6C00,5)}
DEPOT=WORK/'langues'
CODES=tuple(ED)
SPLIT=DEPOT/'separes'
def carte(lg):
    if lg not in ED: raise ValueError(lg)
    return WORK if lg=='en' else DEPOT/lg

def identifier(path):
    with path.open('rb') as f:
        h=f.read(512)
        if h[256:260]==b'NCSD':
            off=struct.unpack_from('<I',h,288)[0]*512
            f.seek(off)
            h=f.read(512)
        if h[256:260]!=b'NCCH':return
        for lg,(code,title,_) in ED.items():
            if h[336:352].rstrip(b'\0')==b'CTR-P-'+code.encode() and struct.unpack_from('<Q',h,280)[0]==title:
                return lg

def reperer(base=ROOT):
    found={}
    for path in sorted(base.iterdir()):
        if path.suffix.lower() not in ('.3ds','.cci','.cxi') or not path.is_file():continue
        lg=identifier(path)
        if lg:
            if lg in found:raise ValueError('Plusieurs cartouches '+lg)
            found[lg]=path
    return found

SOMMES={
    "en": "a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994",
    "fr": "8259aa5bec696ac8815dcc7f9b62bd18c63ba13e6b2826a268fe63ff0ab23b58",
    "de": "4f2e0611274913984577affdae5496b42c51c7ac53190d73a76680e77e2e041e",
    "it": "5bfb59adb94d8b7fe9e7243c14f1d5314322338741c571f994c7cac351116ea4",
    "es": "a8619b2e04464619aa0eac6873d5edaa826aad573434f1a499d902aea9341ad8"
}
