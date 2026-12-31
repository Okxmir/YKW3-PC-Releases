"""Optional location of isolated tests, without touching the game profile."""
from pathlib import Path
import os,re
LOCAL=Path(__file__).resolve().parents[1]/'work'/'essais'
def racine():
    target=os.environ.get('YKW3_ESSAIS')
    if not target:return LOCAL
    path=Path(target)
    if not path.is_absolute() or path.parent==path or not path.is_dir() or path.is_symlink() or path.is_junction():
        raise ValueError('YKW3_ESSAIS shall designate an existing control file')
    return path.resolve(strict=True)

def emplacement(nom,nouveau=False):
    """Refuse collisions and prefer a single result, even between two volumes."""
    if not re.fullmatch(r'[A-Za-z0-9_-]+',nom):raise ValueError(nom)
    base=racine()
    dirs=list(dict.fromkeys([base.resolve(),LOCAL.resolve()]))
    found=[]
    for parent in dirs:
        path=parent/nom
        if path.is_symlink() or path.is_junction() or path.resolve().parent!=parent:raise ValueError(path)
        if path.exists():found.append(path)
    if nouveau:
        if found:raise FileExistsError(found[0])
        return base/nom
    if not found:raise FileNotFoundError(nom)
    if len(found)>1:raise ValueError('Essai présent dans deux dossiers '+nom)
    return found[0]
