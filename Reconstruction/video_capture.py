"""Reread the five variant streams with both players of the recompiled copy. Strictly local result in dedicated control profiles. No parameters, profile or record of an existing part is read."""
import argparse,json,re,subprocess,sys
from pathlib import Path
from game_movies import commandes,OPEN,ANALYSIS,ROOT,WORK
from deliver import DIST,BUILD

SOURCES=('yw3_evbt_0100','yw3_evbt_0200',OPEN,'yw3_evop_0103_en','yw3_eved_0100')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom',type=Path)
    parser.add_argument('--prefixe',default='temoins')
    parser.add_argument('--integrer',action='store_true')
    parser.add_argument('--relire',action='store_true')
    parser.add_argument('--exe',type=Path,default=BUILD/'YoKaiWatch3.exe')
    opt=parser.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]+',opt.prefixe):raise ValueError(opt.prefixe)
    manifest=json.loads((ANALYSIS/'mobiclip.json').read_text('utf8'))
    trials=[]
    for n,name in enumerate(SOURCES):
        trial=opt.prefixe+str(n+1)
        trials.append(trial)
        if opt.relire:continue
        info=manifest[name]
        extra=[]
        if name.startswith('yw3_evbt_'):extra=['--film-hote','logo']
        if name=='yw3_eved_0100':extra+=['--hors-temps-reel']
        command=[sys.executable,'-X','utf8','-u',ROOT/'Reconstruction/trial.py',trial,
            '--exe',opt.exe,'--rom',opt.rom,'--packs',DIST/'HD','--large','--unique','--sans-son',
            '--film-controle',name,'--temoins-video','--commandes',commandes(name,info['seconds']),
            '--duree',str(round(3*info['seconds'])+173)]+extra
        subprocess.run(command,check=True)
    subprocess.run([sys.executable,'-X','utf8','-u',ROOT/'Reconstruction/calibration.py',*trials]+
                   (['--integrer']if opt.integrer else []),check=True)

if __name__=='__main__':main()
