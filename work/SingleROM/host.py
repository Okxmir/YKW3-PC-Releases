from pathlib import Path
import shutil
root=Path('work/SingleROM')
src=root/'Host'
if not src.exists():shutil.copytree(Path('work/partage01/moteur'),src)
for name in ['frontend/sdl.cpp','video/remaster.cpp','platform.cpp','main.cpp','frontend/settings.cpp','frontend/fusion.cpp']:
 p=src/'runtime/src'/name
 t=p.read_text('utf8')
 for a,b in [('Donnees','Data'),('Enseignes.yhp','Graphics.yhp'),('Traduction.yhd','Translation.yhd'),('"Commun"','"Common"'),('"Langues"','"Languages"'),('"sauvegardes"','"Backups"'),('"journaux"','"Logs"'),('Cette édition ne figure pas dans cette compilation.','This edition is not installed.'),('Cartouche européenne introuvable. Ouvre Configurer.exe et ajoute ton fichier dans Jeu, ','No compatible cartridge found. Open Configurer.exe '),('ou place ta cartouche .3ds dans le dossier du jeu ou juste au-dessus.','and select your .3ds file.'),('Le pack HD de cette édition (','The HD pack for this edition ('),(') est incomplet. Ouvre Configurer.exe, choisis la langue dans Jeu puis clique sur « Installer et jouer ».',') is incomplete. Open Configurer.exe and rebuild the HD files.'),('Impossible de creer le dossier Data. Installer dans un dossier accessible en ecriture.','Cannot create the Data folder. Use a writable installation directory.'),('Lance Configurer.exe pour installer les ressources HD de cette edition.','Open Configurer.exe to prepare this edition.'),('Le pack HD %s est incomplet. Lance Configurer.exe et choisis la langue du jeu.','The %s HD pack is incomplete. Open Configurer.exe to finish setup.'),('decodage.yuv','video.yuv'),('chargement.tsv','loading.tsv'),('sauvegardes','Backups'),('capture-ecran','screenshot')]:
  t=t.replace(a,b)
 if name=='video/remaster.cpp' and 'Y3_COLLECT' not in t:
  a='    if(!db.cinema||!db.decoder)return;'
  assert a in t
  t=t.replace(a,'''    // Build matching surfaces from the user's own guest decoder. The worker
    // only records known discrepancies, never a gameplay session or audio.
    if(test() && std::getenv("Y3_COLLECT")) {
        struct Capture {
            std::unordered_map<Triple,uint32_t,KeyHash> wanted;
            std::ofstream output;
            Capture() {
                const auto dir = platform::data_dir();
                std::ifstream src(dir/"frames.idx",std::ios::binary);
                Triple k{};
                while(src.read(reinterpret_cast<char*>(&k),sizeof(k)) && wanted.size()<4096)
                    wanted.emplace(k,uint32_t(wanted.size()));
                output.open(dir/"frames.raw",std::ios::binary);
            }
            void frame(const uint8_t *y,const uint8_t *u,const uint8_t *v){
                if(wanted.empty())return;
                Triple k{digest(y,96000),digest(u,24000),digest(v,24000)};
                auto it=wanted.find(k);
                if(it==wanted.end())return;
                output.write(reinterpret_cast<const char*>(&k),sizeof(k));
                output.write(reinterpret_cast<const char*>(y),96000);
                output.write(reinterpret_cast<const char*>(u),24000);
                output.write(reinterpret_cast<const char*>(v),24000);
                wanted.erase(it);
                output.flush();
            }
        };
        static Capture worker;
        std::lock_guard lk(db.guard);
        for(unsigned n=0;n<h/240;n++)worker.frame(y.data()+96000*n,u.data()+24000*n,v.data()+24000*n);
        return;
    }
'''+a)
 p.write_text(t,encoding='utf8')
