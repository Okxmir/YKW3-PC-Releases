"""Runs the real binary in a new isolated profile. No global input sent to Windows."""
import hashlib, argparse, os, sys, shutil, subprocess, time, struct, json, statistics, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
BUILD=WORK/'build'

def find_rom():
    for src in ROOT.iterdir():
        if src.suffix.lower() not in ('.3ds','.cci'): continue
        with src.open('rb') as f:
            f.seek(0x100)
            if f.read(4)!=b'NCSD': continue
            f.seek(0x120); offset=struct.unpack('<I',f.read(4))[0]*512
            f.seek(offset+0x118)
            if f.read(8)==struct.pack('<Q',0x00040000001d6800): return src
    raise FileNotFoundError('Cartridge Europe 00040000001D6800')

def ceder_le_gpu(exe,args):
    # When a real session starts during a batch, leave only one concurrent
    # background player. Never suspend or send input to the user's game.
    if not args.securite or exe.name.lower()!='yokaiwatch3.exe':return
    try:import psutil
    except ImportError:return
    while True:
        other=[Path(p.info['exe']) for p in psutil.process_iter(['name','exe'])
               if (p.info.get('name') or '').lower()==exe.name.lower() and p.info.get('exe')]
        if len(other)<2 or ROOT/'YoKaiWatch3'/exe.name not in other:return
        time.sleep(2)

def run(args):
    from test_folders import emplacement
    trial=emplacement(args.nom,True)
    rom=Path(args.rom).resolve(strict=True) if args.rom else find_rom()
    exe=Path(args.exe).resolve()
    if not exe.is_file(): raise FileNotFoundError(str(exe))
    ceder_le_gpu(exe,args)
    with exe.open('rb') as f: identity=hashlib.file_digest(f,'sha256').hexdigest()
    trial.mkdir(parents=True)
    data=trial/'profil';data.mkdir()
    if args.film_controle:
        # Exercise the game's own movie decoder through its opening player.
        # Only the disposable test profile sees this RomFS overlay. Production
        # and story playback always use their original assets and audio.
        film=args.film_controle
        media=WORK
        if re.fullmatch('yw3_evop_0103_(fr|it|es|de)',film):
            from editions import carte,identifier
            if identifier(rom)!=film[-2:]:raise ValueError('Incompatible video language and cartridge')
            media=carte(film[-2:])
        registered=json.loads((media/'analyses/mobiclip.json').read_text('utf8'))
        if not re.fullmatch(r'yw3_ev[a-z0-9_]+',film) or film not in registered:raise ValueError(film)
        source=media/'extrait/romfs/mov'/(film+'.moflex')
        if args.film_hote=='logo' and film not in ('yw3_evbt_0100','yw3_evbt_0200','yw3_evlg_0000','yw3_eved_0100'):
            raise ValueError('Test flow incompatible with the first drive')
        if film not in ('yw3_evlg_0000','yw3_evop_0003_eu'):
            host='yw3_evlg_0000' if args.film_hote=='logo' else 'yw3_evop_0003_eu'
            target=data/'mods/yw3/ControleFilm/romfs/mov'/(host+'.moflex')
            target.parent.mkdir(parents=True)
            shutil.copyfile(source,target)
            with source.open('rb') as src,target.open('rb') as out:
                if hashlib.file_digest(src,'sha256').digest()!=hashlib.file_digest(out,'sha256').digest():
                    raise IOError(film)
    if args.complements:
        source=Path(args.complements).resolve()
        target=data/'mods/yw3/Complements/textures'
        target.mkdir(parents=True)
        for img in source.glob('*.png'):
            if not img.is_symlink(): shutil.copy2(img,target/img.name)
    if args.reprendre:
        source=emplacement(args.reprendre)/'profil'
        if not source.resolve().is_relative_to(source.parent.resolve()): raise ValueError(source)
        for directory in ('games','extdata','sdmc','shared'):
            if (source/directory).exists(): shutil.copytree(source/directory,data/directory)
        if (source/'console_id').is_file(): shutil.copy2(source/'console_id',data/'console_id')
    # Only for isolated UI checks using a developer checkpoint. The user
    # installation and the launcher always keep separate title directories.
    if getattr(args,'copie_edition',False):
        from editions import ED,identifier
        lg=identifier(rom)
        if not args.reprendre or lg not in ED or lg=='en': raise ValueError('Unable to regain control')
        src=data/'games'/'00040000001d6800'
        target=src.with_name('%016x'%ED[lg][1])
        if not src.is_dir() or target.exists():raise ValueError('Non-compliant starting profile')
        shutil.copytree(src,target)
    settings=dict(language=args.langue,fullscreen=0,gpu_renderer=1,show_launcher=0,vsync=1,check_updates=0,
        resolution=args.echelle,window_height=args.hauteur,hud_size=100,single_screen=int(args.unique),
        widescreen=int(args.large),frame_interpolation=int(args.interp),hd_focus=int(not args.sans_nettete),smooth_edges=int(not args.sans_lissage),volume=0,ai_upscale=0,online=0)
    if args.defaut and (args.interp or args.sans_nettete or args.sans_lissage):
        raise ValueError('Explicit rendering options require a control profile.')
    if not args.defaut:
        (data/'settings.ini').write_text(''.join(f'{k}={v}\n' for k,v in settings.items()),encoding='utf8')
    env={**os.environ,'YKW3_TEST_DATA':str(data),'YW2_FPS':'1','YW2_CONTROL':str(trial),
        'YKW3_MOVIE_TRACE':'1','YW2_DUMP_AUDIO':str(trial/'jeu.wav'),'YKW3_TEXTURE_TRACE':'1'}
    env.pop('YKW3_TIMED_VIDEO',None)
    if args.film_controle and not args.temoins_video:env['YKW3_TIMED_VIDEO']='1'
    if args.sans_son: env.pop('YW2_DUMP_AUDIO',None)
    env.pop('YKW3_TEST_SOUND',None)
    if args.son_detail:
        if args.sans_son:raise ValueError('The sound record requires the output of the mixer')
        env['YKW3_TEST_SOUND']='1'
    if args.temoins_video:env['YKW3_TEST_PLANES']='1'
    env.pop('YKW3_OFFLINE_YUV',None)
    if args.hors_temps_reel:
        if not (args.temoins_video and args.film_controle and args.sans_son and not args.defaut):
            raise ValueError('Out-of-real-time collection reserved for silent witnesses out of game profile')
        env['YKW3_OFFLINE_YUV']='1'
    if args.synchrone: env['YW2_GPU_HOLD_CPU']='1'
    if args.f10: env['YW2_DUMP_HD']='1'
    if args.securite: env['YKW3_TEST_BACKUP']='1'
    if args.vanille: env['YKW3_ORIGINAL']='1'
    if args.packs: env['YKW3_TEST_PACK']=str(Path(args.packs).resolve())
    if args.scenario:
        if args.commandes or not re.fullmatch('[a-z0-9-]+',args.scenario):
            raise ValueError('Choose a simple scenario name or command line.')
        seq=(ROOT/'Reconstruction/scenarios'/(args.scenario+'.cmdtxt')).read_text('ascii')
        (trial/'cmd').write_text(seq.strip()+'\n',encoding='ascii')
    elif args.commandes: (trial/'cmd').write_text(args.commandes.replace(';','\n')+'\n',encoding='ascii')
    # The default settings need no command line, but independent verification
    # copies on another volume can point to the one unmodified cartridge.
    command=[str(exe)] if args.defaut and not args.rom else [str(exe),'--play',str(rom)]
    t0=time.monotonic()
    with (trial/'jeu.log').open('wb') as log:
        proc=subprocess.Popen(command,env=env,cwd=exe.parent,stdin=subprocess.DEVNULL,stderr=log,stdout=log,creationflags=subprocess.CREATE_NO_WINDOW)
        (trial/'pid').write_text(str(proc.pid))
        print(trial.name,proc.pid,flush=True)
        try:
            import psutil
            observer=psutil.Process(proc.pid)
            with (trial/'memoire.tsv').open('w',encoding='ascii') as usage:
                usage.write('seconds\tprivateMiB\tresidentMiB\tsystemFreeMiB\thandles\n')
                while True:
                    try:
                        info=observer.memory_info()
                        usage.write(f'{time.monotonic()-t0:.2f}\t{info.private//1048576}\t{info.rss//1048576}\t{psutil.virtual_memory().available//1048576}\t{observer.num_handles()}\n')
                        usage.flush()
                    except psutil.Error: pass
                    try:
                        code=proc.wait(timeout=1)
                        break
                    except subprocess.TimeoutExpired:
                        if time.monotonic()-t0>=args.duree: raise
        except subprocess.TimeoutExpired:
            (data/'fin').touch()
            try: code=proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.terminate();proc.wait()
                code=124
    elapsed=time.monotonic()-t0
    s=(trial/'jeu.log').read_text(encoding='utf8',errors='replace')
    fps=list(map(float,re.findall(r'mesure: .*?fps=(\d+\.\d+)',s)))
    with exe.open('rb') as f:
        if identity!=hashlib.file_digest(f,'sha256').hexdigest():raise RuntimeError('The program changed during the test')
    metrics=dict(exit=code,sha256=identity,duree=round(elapsed,3),screenshots=len(list(trial.glob('*.png'))),
        params=vars(args),frames_5s=fps,median=statistics.median(fps) if fps else None)
    (trial/'mesures.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2,default=str),encoding='utf8')
    print(code,round(elapsed,2),str(fps[:8]))
    print(s[-900:])
    return code

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('nom')
    p.add_argument('--rom',help='Image .3ds européenne locale explicitement choisie')
    p.add_argument('--exe',default=str(BUILD/'YoKaiWatch3.exe'))
    p.add_argument('--commandes',default='')
    p.add_argument('--scenario',help='Nom du scénario fourni, sans extension')
    p.add_argument('--reprendre')
    p.add_argument('--complements')
    p.add_argument('--film-controle',help='Identifiant local à soumettre au décodeur dans le profil de test')
    p.add_argument('--film-hote',choices=('ouverture','logo'),default='ouverture',help='Lecteur employé pour le test vidéo')
    p.add_argument('--duree',type=int,default=120)
    p.add_argument('--echelle',type=int,default=5)
    p.add_argument('--hauteur',type=int,default=1080)
    p.add_argument('--langue',type=int,default=2)
    p.add_argument('--copie-edition',action='store_true',help='Réserver une copie du point de test anglais dans le seul profil isolé')
    p.add_argument('--packs')
    for flag in ['unique','large','interp','f10','vanille','defaut','synchrone','sans-son','son-detail','securite','sans-nettete','sans-lissage','temoins-video','hors-temps-reel']:
        p.add_argument('--'+flag,action='store_true')
    sys.exit(run(p.parse_args()))
