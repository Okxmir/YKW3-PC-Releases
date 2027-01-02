"""Prepare the optional renderer in user storage. Never install into system Python."""
from pathlib import Path
import os, sys, shutil, subprocess
if sys.version_info < (3,12):
    raise SystemExit('Install Python 3.12 or later and its venv package.')
if '--textures' not in sys.argv and not shutil.which('ffmpeg'):
    raise SystemExit('Install ffmpeg with Mobiclip support for HD movies.')
base = Path(__file__).resolve().parent
env = Path(os.environ['Y3_HOME'])/'Runtime'/('venv-'+sys.implementation.cache_tag)
custom = os.environ.get('YKW3_PYTHON')
python = Path(custom) if custom else env/'bin/python'
if not custom and not (env/'hd-v1.ready').exists():
    print('@1 Preparing the HD renderer',flush=True)
    subprocess.run([sys.executable,'-I','-m','venv',env],check=True)
    install=[python,'-I','-m','pip','install','--only-binary=:all:','--disable-pip-version-check']
    subprocess.run(install+['numpy>=2,<3','Pillow>=11,<14','zstandard>=0.23,<1'],check=True)
    subprocess.run(install+['torch>=2.7,<3','--index-url','https://download.pytorch.org/whl/cpu'],check=True)
    (env/'hd-v1.ready').touch()
os.execv(python,[str(python),'-I','-B','-u',str(base/'entry.py'),*sys.argv[1:]])
