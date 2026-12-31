from pathlib import Path
src={lang:Path(('../langues/'+lang if lang!='en' else '..')+'/extrait/code.bin').read_bytes() for lang in ['fr','en','de','it','es']}
for a in [0x53b558,0x115230,0x74d918,0x503244,0x85e0ac,0x74d044,0x74d9cc]:
 p=a-0x100000
 print(hex(a),src['fr'][p:p+16].hex(),[(k,d[p:p+64]==src['fr'][p:p+64],hex(d.find(src['fr'][p:p+32])+0x100000)) for k,d in src.items()])
