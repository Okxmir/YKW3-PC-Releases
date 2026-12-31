"""Build the selected cartridge locally. The receipt contains no user paths."""
import json,os,sys,subprocess,time,shutil,hashlib,tempfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from bootstrap import status,setup,digest
ROOT=BASE.parent
LANG=os.environ['Y3_LANGUAGE']
assert LANG in ('en','fr','it','es','de')
WORK=Path(os.environ['Y3_WORK'])
PACK=Path(os.environ['Y3_PACK'])
DATA=ROOT/'Data'
MOVIES='--textures' not in sys.argv
SCOPE='full' if MOVIES else 'textures'
receipt=DATA/f'{LANG}-{SCOPE}.json'
catalog=json.loads((BASE/'catalog.json').read_text('ascii'))
wanted={k:v for k,v in catalog.items() if k.startswith(('Common/',f'Languages/{LANG}/')) and (MOVIES or k.endswith(('.yhd','.yhp')))}
assert len(wanted)==(37 if MOVIES else 16)
def fingerprint(path):
    s=path.stat()
    return [s.st_size,s.st_mtime_ns]
def backup(path):
    if path.exists():path.rename(path.with_name(path.name+'.previous-'+str(time.time_ns())))
PAD_KEY=f'Languages/{LANG}/Graphics.yhp'
REV='cartridge-pad-1'
def refresh_menu():
    path=PACK/PAD_KEY
    status(62,'Updating all 25 Yo-kai Pad icons')
    WORK.mkdir(exist_ok=True,parents=True)
    if not ((WORK/'tiles.bin').is_file() and (WORK/'Index/textures.tsv').is_file()):
        setup(False)
        extract()
    else:
        sys.path.insert(1,str(ROOT/'Runtime/Packages'))
        try:import zstandard
        except ImportError:setup(False)
    import pad
    pad.refresh(path,WORK,LANG)
    actual=digest(path)
    for mode in ('full','textures'):
        rec=DATA/f'{LANG}-{mode}.json'
        if not rec.is_file():continue
        try:entries=json.loads(rec.read_text('ascii'))
        except ValueError:continue
        if not isinstance(entries,dict) or PAD_KEY not in entries:continue
        entries[PAD_KEY]=[*fingerprint(path),actual,actual==catalog[PAD_KEY][1],REV]
        tmp=rec.with_suffix('.updating')
        tmp.write_text(json.dumps(entries,indent=1),encoding='ascii')
        tmp.replace(rec)
cached={}
def previous():
    # A verified compact pack can be shared across languages. This receipt
    # is committed before the atomic archive swap, so either file is usable
    # even if Windows reboots between the two operations.
    for key,v in compact_records().items():
        if key in wanted and isinstance(v,list) and len(v)==4 and isinstance(v[2],str):
            yield key,v
    # Match the current edition first. Another edition may vouch only for shared files.
    for rec in dict.fromkeys([receipt, *DATA.glob('??-*.json')]):
        try:rows=json.loads(rec.read_text('ascii'))
        except (ValueError,OSError):continue
        if not isinstance(rows,dict):continue
        for key in wanted.keys() & rows.keys():
            if not key.startswith('Common/') and not rec.name.startswith(LANG+'-'):continue
            v=rows[key]
            if isinstance(v,list) and len(v)>=4 and isinstance(v[2],str) and len(v[2])==64:
                yield key,v
def check():
    cached.clear()
    old={}
    for k,v in previous():
        if k in cached:continue
        p=PACK/k
        if not p.is_file():continue
        if fingerprint(p)==v[:2] and (not k.endswith('.yht') or v[2]==catalog[k][1]):
            cached[k]=v
        else:old.setdefault(k,set()).add(v[2])
    for k in old.keys()-cached.keys():
        p=PACK/k
        if digest(p) not in (old[k]|{catalog[k][1]}):backup(p)
    if cached.keys()!=wanted.keys():return False
    entry=cached[PAD_KEY]
    return 'ready' if entry[2]==catalog[PAD_KEY][1] or entry[4:]==[REV] else 'icons'
def verify(updated=False,jobs=None):
    records={}
    for i,(k,(size,sha)) in enumerate(wanted.items()):
        status(93+6*i//len(wanted),'Checking HD files   '+str(i+1)+' / '+str(len(wanted)))
        p=PACK/k
        if not p.is_file() or p.stat().st_size<16:raise ValueError('Missing HD output '+k)
        v=cached.get(k)
        stamp=fingerprint(p)
        if v and v[:2]==stamp:actual=v[2]
        elif jobs and k in jobs and jobs[k][0]==stamp:actual=jobs[k][1].result()
        else:actual=digest(p)
        if stamp!=fingerprint(p):raise IOError('File changed during verification: '+k)
        records[k]=[*fingerprint(p),actual,actual==sha]
        if updated and k==PAD_KEY:records[k].append(REV)
        print(k,'exact' if actual==sha else 'local render',actual,flush=True)
        if k.endswith('.yht') and actual!=sha:raise ValueError('Incorrect movie index '+k)
    tmp=receipt.with_suffix('.partial')
    tmp.write_text(json.dumps(records,indent=1),encoding='ascii')
    tmp.replace(receipt)
    status(99,'Reference files matched   '+str(sum(v[3] for v in records.values()))+' / '+str(len(records)))
def source():
    from codec import EXTRACT,ANALYSIS
    marker=WORK/'source.ready'
    if not marker.exists() or not (EXTRACT/'yw_a.fa').exists():
        status(32,'Reading the cartridge')
        backup(WORK/'Source')
        subprocess.run([ROOT/'tools/ctrx.exe',os.environ['Y3_ROM'],WORK/'Source'],cwd=WORK,check=True)
        if not (EXTRACT/'yw_a.fa').exists():raise ValueError('Missing game data')
        marker.write_text(LANG)
def extract():
    from codec import ANALYSIS
    source()
    if not all(p.is_file() for p in (WORK/'tiles.bin',ANALYSIS/'textures.tsv',ANALYSIS/'extraction.json')):
        import scan,unpack
        status(34,'Indexing textures')
        for p in (WORK/'tiles.bin',WORK/'tiles.part',ANALYSIS/'textures.tsv',ANALYSIS/'keys.txt'):backup(p)
        scan.scan()
        status(36,'Decoding texture tiles')
        unpack.main()
    for item in ('extraction','index'):
        if json.loads((ANALYSIS/(item+'.json')).read_text('utf8'))['errors']:raise ValueError('Incomplete texture extraction')
def main(current):
    if current:
        if current=='icons':refresh_menu()
        if not receipt.exists():verify(updated=True)
        status(99,'HD files ready')
        return
    WORK.mkdir(exist_ok=True,parents=True)
    remaining=sum(v[0] for k,v in wanted.items() if not (PACK/k).exists())
    if shutil.disk_usage(ROOT).free<remaining+6*2**30:raise OSError('Insufficient disk space for HD files')
    from concurrent.futures import ThreadPoolExecutor
    import threading
    def movie_work():
        import video
        video.prepare_indexes()
        # The alternate frame decoder has a private profile and waits for the x64 module.
        for n,info in video.selected().items():
            dest=video.LOCAL if '0103' in n else video.COMMON
            if info['variants'] and not (dest/(n+'.yvc')).exists():
                video.calibrate.prepare(n)
    done=threading.Event()
    jobs={}
    def watch(pool):
        # Producers atomically rename each finished archive. Hash while the GPU moves on.
        while not done.is_set():
            for k in wanted.keys()-cached.keys()-jobs.keys():
                p=PACK/k
                if k!=PAD_KEY and p.is_file():jobs[k]=(fingerprint(p),pool.submit(digest,p))
            done.wait(.6)
    with ThreadPoolExecutor(max_workers=3) as pool:
        # ctrx reads the cartridge without the Python renderer libraries.
        first=pool.submit(source)
        setup(MOVIES)
        first.result()
        extract()
        movies=pool.submit(movie_work) if MOVIES else None
        watcher=pool.submit(watch,pool)
        try:
            status(37,'Starting the HD renderer')
            from enhance import Anime
            from render import Producer,LOCAL
            import graphics
            net=Anime()
            status(38,'Building HD textures')
            movie_frames=0
            if MOVIES:
                import estimate,video
                movie_frames=sum(estimate.frames_left(video.selected(),video.COMMON,LOCAL).values())
            Producer(net).build(movie_frames=movie_frames)
            status(63,'Finishing interface and lettering')
            if not (LOCAL/'Graphics.yhp').exists():graphics.build()
            elif PAD_KEY not in cached or (cached[PAD_KEY][2]!=catalog[PAD_KEY][1] and cached[PAD_KEY][4:]!=[REV]):refresh_menu()
            if MOVIES:
                status(65,'Preparing HD movies')
                movies.result()
                import video
                video.build(net)
            print("#eta render 0",flush=True)
        finally:
            done.set()
            watcher.result()
        verify(updated=True,jobs=jobs)
def run(current):
    main(current)
    try:
        from launcher import create
        create(ROOT,WORK,PACK,LANG)
    except Exception as exc:
        print('Using built-in launcher theme:',repr(exc),flush=True)

def build():
    # Original installs may contain reusable indexes, debug logs or other files.
    # Only a private scratch directory created here is eligible for cleanup.
    global WORK
    DATA.mkdir(exist_ok=True)
    if '--verify' in sys.argv:verify();return
    current=check()
    if WORK.exists() or current=='ready':
        return run(current)
    original=WORK
    original.parent.mkdir(exist_ok=True,parents=True)
    scratch=tempfile.TemporaryDirectory(prefix=LANG+'-',dir=original.parent,
                                        delete=False,ignore_cleanup_errors=True)
    WORK=Path(scratch.name)
    os.environ['Y3_WORK']=str(WORK)
    try:
        # codec, scan and the movie decoder see this path at first import.
        # Packs, runtime, native modules, receipts and saves live outside it.
        run(current)
    except BaseException:
        # Preserve the decoder logs and resume the same indexes on retry.
        if not original.exists():
            try:WORK.rename(original)
            except OSError:print('Retained build files in',WORK,flush=True)
        raise
    else:
        scratch.cleanup()
    finally:
        WORK=original
        os.environ['Y3_WORK']=str(original)

def compact_records():
    try:records=json.loads((DATA/'CompactHD.json').read_text('ascii'))
    except (OSError,ValueError):return {}
    return records if isinstance(records,dict) else {}

def compact():
    """Explicit, offline maintenance. Only rewrite recognized generated packs."""
    import struct,zlib
    sys.path.insert(1,str(ROOT/'Runtime/Packages'))
    import numpy as np
    import zstandard as zstd
    from concurrent.futures import ThreadPoolExecutor
    head=struct.Struct('<8sII')
    tex=struct.Struct('<QHHHHQII')
    film=struct.Struct('<QQQQIIII')
    kinds={'.yhd':(b'YWHDTX02',tex),'.yhv':(b'YWHDFM02',film),'.yvc':(b'YWHDVC02',film)}
    done=compact_records()
    trusted={k:{v[1]} for k,v in catalog.items()}
    for rec in DATA.glob('??-*.json'):
        try:rows=json.loads(rec.read_text('ascii'))
        except (OSError,ValueError):continue
        if not isinstance(rows,dict):continue
        for key,v in rows.items():
            if key in trusted and isinstance(v,list) and len(v)>=4 and isinstance(v[2],str):
                trusted[key].add(v[2])

    def convert(r,data,is_tex):
        if not is_tex:
            if zlib.crc32(data)!=r[7]:raise ValueError('Movie frame CRC')
            if not data.startswith(b'\xff\xd8') or len(data)>=300000:return data,r[7]
            alt=zstd.ZstdCompressor(level=1,write_checksum=True).compress(data)
            if len(alt)*10>=len(data)*9:return data,r[7]
            if zstd.ZstdDecompressor().decompress(alt)!=data:raise ValueError('Movie verification')
            return alt,zlib.crc32(alt)
        if r[7]==2:return data,2
        _,w,h,fmt,scale,_,_,flag=r
        n=w*h*scale*scale*4
        if not (flag==1 and 0<w<=1024 and 0<h<=1024 and scale in (2,4) and
                zstd.frame_content_size(data)==n and zstd.get_frame_parameters(data).has_checksum):
            raise ValueError('Texture dimensions or flags')
        raw=zstd.ZstdDecompressor().decompress(data,allow_extra_data=False)
        planes=np.frombuffer(raw,np.uint8).reshape(-1,4).T.copy()
        alt=zstd.ZstdCompressor(level=2,write_checksum=True).compress(planes)
        if len(alt)>=len(data):return data,1
        verify=zstd.ZstdDecompressor().decompress(alt)
        if np.frombuffer(verify,np.uint8).reshape(4,-1).T.tobytes()!=raw:
            raise ValueError('Texture verification')
        return alt,2

    def rewrite(path,tmp,pool):
        magic,row=kinds[path.suffix]
        is_tex=row is tex
        index=5 if is_tex else 3
        with path.open('rb') as src,tmp.open('wb') as dst:
            prefix=src.read(head.size)
            tag,count,stride=head.unpack(prefix)
            if tag!=magic or stride!=row.size or not 1<=count<=90000:raise ValueError(path.name)
            rows=list(row.iter_unpack(src.read(stride*count)))
            if len(rows)!=count:raise ValueError('Truncated index')
            dst.write(prefix);dst.write(bytes(stride*count))
            table=[]
            def batch():
                for r in rows:
                    off,size=r[index:index+2]
                    if off!=src.tell() or not 0<size<=(96 if is_tex else 8)*2**20:raise ValueError('Invalid offset')
                    data=src.read(size)
                    if len(data)!=size:raise ValueError('Truncated media')
                    yield r,data
            def work(pair):return pair[0],convert(*pair,is_tex)
            # The embedded Python 3.14 bounds queued work even for long movies.
            for r,(data,flag) in pool.map(work,batch(),buffersize=4):
                record=list(r)
                record[index:index+2]=dst.tell(),len(data)
                record[7]=flag
                table.append(row.pack(*record));dst.write(data)
            if src.read(1):raise ValueError('Unexpected trailing data')
            dst.seek(head.size);dst.write(b''.join(table));dst.flush();os.fsync(dst.fileno())

    saved=skipped=0
    root=PACK.absolute()
    if PACK.resolve()!=root:raise ValueError('Linked asset directory')
    with ThreadPoolExecutor(max_workers=3) as pool:
        installed=[k for k in sorted(catalog,key=lambda k:catalog[k][0])
                   if (PACK/k).suffix in kinds and (PACK/k).is_file()]
        for i,key in enumerate(installed):
            path=PACK/key
            status(i*100//len(installed),'Checking '+path.name)
            if path.resolve()!=path.absolute() or not path.resolve().is_relative_to(root) or path.stat().st_nlink!=1:
                skipped+=1
                print('Skipped shared file',key,flush=True);continue
            before=fingerprint(path)
            if isinstance(done.get(key),list) and done[key][:2]==before:continue
            print('Checking',key,flush=True)
            old=digest(path)
            if old not in trusted[key]:
                skipped+=1
                print('Skipped unknown file',key,flush=True);continue
            if shutil.disk_usage(path.parent).free<before[0]+256*2**20:
                skipped+=1
                print('Insufficient temporary space for',key,flush=True);continue
            with tempfile.TemporaryDirectory(dir=path.parent,prefix='compact-') as tmpdir:
                tmp=Path(tmpdir)/path.name
                rewrite(path,tmp,pool)
                use=tmp.stat().st_size<before[0]
                after=fingerprint(tmp) if use else before
                sha=digest(tmp) if use else old
                if fingerprint(path)!=before or path.stat().st_nlink!=1:raise IOError('Pack changed during compaction')
                done[key]=[*after,sha,sha==catalog[key][1]]
                with tempfile.NamedTemporaryFile(dir=DATA,delete=False) as receipt_tmp:
                    receipt_tmp.write(json.dumps(done,indent=1).encode('ascii'))
                    receipt_tmp.flush();os.fsync(receipt_tmp.fileno())
                os.replace(receipt_tmp.name,DATA/'CompactHD.json')
                if use:os.replace(tmp,path)
                saved+=before[0]-after[0]
                print('Saved',before[0]-after[0],'bytes',flush=True)
    print('Total saved:',saved,'bytes',flush=True)
    status(100,f'Saved {saved/1e6:,.1f} MB'+(f' / {skipped} skipped (see log)' if skipped else ''))

if __name__=='__main__':
    if '--compact-hd' in sys.argv:compact()
    else:build()
