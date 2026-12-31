from pathlib import Path
import csv
folder=Path(__file__).parent
records={}
for lg in ('fr','de','it','en','es'):
    idx=folder.parent/'SingleROM/Proof'/lg/'Index'
    if lg=='fr':idx=Path('D:/YoKaiWatch3-1080p/Verifications/SingleROM/fr/Index')
    if not (idx/'keys.txt').exists():continue
    with (idx/'textures.tsv').open(encoding='utf8') as f:
        for a,k in zip(csv.DictReader(f,delimiter='\t'),(idx/'keys.txt').read_text().splitlines()):
            n=a['name']
            if '/result_capture_' in n and n.endswith('/000.xi'):
                print(lg,k,n)
                records[k]=(n,k,a)
print(len(records))
assert len(records)==12
code=(folder/'fusion.cpp').read_text('utf-8')
header=(folder/'Hudfr/p1.tsv').read_text('utf-8').splitlines()[0]
for k,(n,_,a) in records.items():
    assert '0x'+k+'ULL' in code
    bottom=int('_d00' in n)
    row=[bottom,1,k,a['w'],a['h'],a['fmt'],6,0,0,a['w'],a['h'],1,0]
    # Exercise each atlas in isolation, including the case when only
    # the top is localized and the touch plane has generic content.
    lines=[header,'\t'.join(map(str,row))]
    if not bottom:lines.append('1\t1\t9f2840c242dda948\t256\t512\t13\t6\t0\t209\t54\t240\t1\t0')
    (folder/('single-atlas-'+k+'.tsv')).write_text('\n'.join(lines)+'\n')
