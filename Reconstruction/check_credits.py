"""Completely re-reads localized generic files, including decoder variants."""
import json,io,zlib,time
from pathlib import Path
import psutil
from PIL import Image,JpegImagePlugin
from cartridges import CODES,carte,SPLIT
from deliver import PROOF,ecrire,digest
from install_language import catalogue
from verify import tx,mv,check,verify_movie

def controler(lg):
    source=carte(lg)/'analyses'
    prefixe='yw3_evop_0103_'+lg
    pack=SPLIT/'Langues'/lg
    meta=json.loads((source/'mobiclip.json').read_text('utf8'))[prefixe]
    check(meta['height']==240 and meta['width']==400 and meta['frames']==7320,prefixe)
    for _,n,size,sha in catalogue(lg):
        if not n.startswith(prefixe+'.'):continue
        f=pack/n
        check(f.stat().st_size==int(size) and digest(f)==sha,n)
    tx.ANALYSIS=source
    _,bilan=verify_movie((pack/(prefixe+'.yhv'),meta,True))
    check(bilan['jpeg_decoded']==bilan['jpeg_checked']==meta['unique'],lg+' images')
    if lg!='en':
        origine=[tuple(int(k,16) for k in ligne.split()) for ligne in (source/(prefixe+'.frames')).read_text('ascii').splitlines()]
        positions=json.loads((source/'positions.json').read_text())
        cles={tuple(p[:3]):tuple(p[3:]) for p in positions}
        supplement=pack/(prefixe+'.yvc')
        donnees=json.loads((source/'variantes.json').read_text('utf8'))['pack']
        check(len(cles)==len(positions)==donnees['images'] and digest(supplement)==donnees['sha256'],prefixe+' supplément')
        with supplement.open('rb') as f:
            check(mv.HEADER.unpack(f.read(mv.HEADER.size))==(b'YWHDVC02',len(cles),mv.ENTRY.size),supplement)
            records=[mv.ENTRY.unpack(f.read(mv.ENTRY.size)) for _ in cles]
            for y,u,v,offset,n,i,j,crc in records:
                check(f.tell()==offset and j==0 and 0<=i<len(origine) and origine[i]==cles.pop((y,u,v)),(lg,i))
                b=f.read(n)
                check(len(b)==n and zlib.crc32(b)==crc and b[-2:]==b'\xff\xd9',(lg,i,'CRC'))
                with Image.open(io.BytesIO(b)) as im:
                    check(im.format=='JPEG' and im.mode=='RGB' and im.size==(1600,960) and JpegImagePlugin.get_sampling(im)==0,(lg,i,'4:4:4'))
                    im.load()
            check(not f.read(1) and not cles,supplement)
        bilan['variantes_decodees']=len(records)
    return bilan

if __name__=='__main__':
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    debut=time.monotonic()
    anciens=tx.ANALYSIS
    try:
        # English supplements have separate evidence in drive-variants.json.
        resultats={lg:controler(lg) for lg in CODES[1:]}
    finally:
        tx.ANALYSIS=anciens
    ecrire(PROOF/'generiques-eu.json',json.dumps(resultats,ensure_ascii=False,indent=2))
    print(sum(a['jpeg_decoded'] for a in resultats.values()),'JPEG uniques et',
          sum(a['variantes_decodees'] for a in resultats.values()),'suppléments, en',round(time.monotonic()-debut,1),'s.')
