"""Index the two archives without changing them. Absolute addresses in each .fa file."""
import collections, csv, json, mmap, struct
from pathlib import Path
from codec import EXTRACT, ANALYSIS, arc_index, expand

def xpck(data, pos, size):
    count, entry, names, base, n1, n2, n3 = struct.unpack_from('<6HI',data,pos+4)
    count &= 0xfff
    entry, names, base = entry*4, names*4, base*4
    if not (20 <= entry <= entry+12*count <= names <= base <= size):
        raise ValueError('Table XPCK hors limites')
    strings = expand(data[pos+names:pos+base]) if count else b''
    for i in range(count):
        _,np,lo,sz,hi,top = struct.unpack_from('<IHHHBB',data,pos+entry+12*i)
        a,b = base+4*(lo+(hi<<16)), sz+(top<<16)
        if a+b>size or np>=len(strings):
            raise ValueError(f'Entrée XPCK {i}, {a}+{b}>{size} ou nom {np}/{len(strings)}')
        name = strings[np:strings.index(0,np)].decode('cp932',errors='replace')
        yield name, pos+a, b

def category(name):
    p=name.lower()
    if '.xf/' in p or 'font' in p or p.startswith('fnt/'): return 'polices'
    if any(x in p for x in ('bustup','face_icon','chara_icon','mini_face','portrait')): return 'portraits'
    if any(x in p for x in ('medal_icon','dx_medal','medallium')): return 'medailles'
    if any(x in p for x in ('item_icon','item_img','itemicon')): return 'objets'
    if any(x in p for x in ('map_caption','telop','/help/','_name','titlelogo','/text/')): return 'libelles'
    if any(x in p for x in ('photo','ev_pic','quest_img','story_img','warp_img')): return 'illustrations'
    if p.startswith(('data/menu/','data/layout/','data/2d/')) or '.xa/' in p: return 'interface'
    if '/character/' in p:
        first = p.split('/character/')[1][0]
        return {'y':'yokai','i':'accessoires','p':'personnages','c':'personnages','x':'personnages'}.get(first,'personnages')
    if '/map/' in p: return 'decors'
    if '/eff/' in p: return 'effets'
    if '/event/' in p: return 'evenements'
    if '.ctpk' in p: return 'ctpk'
    return 'autres'

def scan():
    ANALYSIS.mkdir(parents=True,exist_ok=True)
    bytype, byformat, categories = (collections.Counter() for _ in range(3))
    errors,summary=[],{}
    with (ANALYSIS/'images.tsv').open('w',encoding='utf-8',newline='') as table:
        writer=csv.writer(table,delimiter='\t',lineterminator='\n')
        writer.writerow(['archive','name','at','size','cat','fmt','bits','w','h','levels','tile_at','tile_len','tile_pad','image_len'])
        for fa in sorted(EXTRACT.glob('*.fa')):
            with fa.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_COPY) as m:
                indexed=set()
                entries=arc_index(m)
                def visit(path,a,n,depth=0):
                    if depth>10: raise ValueError('XPCK imbriqué trop profondément')
                    tag=m[a:a+4]
                    if tag==b'XPCK':
                        bytype['XPCK']+=1
                        try:
                            for name,offset,size in xpck(m,a,n):
                                visit(path+'/'+name,offset,size,depth+1)
                        except (ValueError,struct.error) as error:
                            errors.append([fa.name,path,a,str(error)])
                    elif tag==b'IMGC' and a not in indexed:
                        indexed.add(a)
                        fmt,levels,bits=m[a+10],m[a+12],m[a+13]
                        w,h=struct.unpack_from('<HH',m,a+16)
                        tile_at=struct.unpack_from('<I',m,a+28)[0]
                        tile_len,pad,img=struct.unpack_from('<III',m,a+52)
                        if tile_at+pad+img>n:
                            errors.append([fa.name,path,a,'Sections IMGC hors limites'])
                        bytype['IMGC']+=1
                        cat=category(path)
                        categories[cat]+=1
                        byformat[f'{fmt}-{bits}bpp']+=1
                        writer.writerow([fa.name,path,a,n,cat,fmt,bits,w,h,levels,tile_at,tile_len,pad,img])
                    elif tag==b'CTPK':
                        bytype['CTPK']+=1
                        writer.writerow([fa.name,path,a,n,category(path),-1,0,0,0,0,0,0,0,0])
                    elif path.endswith('.xi'):
                        errors.append([fa.name,path,a,f'Signature {tag.hex()}'])
                with (ANALYSIS/(fa.name+'.tsv')).open('w',encoding='utf-8') as out:
                    for p,a,n in sorted(entries,key=lambda r:r[1]):
                        out.write(f'{p}\t{a}\t{n}\n')
                        visit(p,a,n)
                # Cross-check signatures independently of the nesting and file extensions.
                pos,missing=0,0
                while (pos:=m.find(b'IMGC00',pos))>=0:
                    if pos not in indexed:
                        missing+=1
                        visit(f'orphelin/{pos}.xi',pos,len(m)-pos)
                    pos+=6
                summary[fa.name]=dict(root=len(entries),images=len(indexed),orphans=missing)
                print(fa.name,summary[fa.name],flush=True)
    summary.update(types=dict(bytype),formats=dict(byformat),categories=dict(categories),errors=len(errors))
    (ANALYSIS/'index.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    (ANALYSIS/'scan-errors.json').write_text(json.dumps(errors,ensure_ascii=False,indent=2),encoding='utf8')
    print(summary,errors[:3])
if __name__=='__main__': scan()
