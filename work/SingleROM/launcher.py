from pathlib import Path
src=Path(__file__).parent
t=Path('work/partage01/Kit.cs').read_text('utf8')
t=t[:t.index('    string ini=')]
for a,b in [('Donnees','Data'),('Anglais','English'),('Français','French'),('Allemand','German'),('Italien','Italian'),('Espagnol','Spanish'),('construction.log','Build.log'),('outils','Compiler'),('atelier','Work'),('Échec de ','Failed to run '),('Voir ','See '),('Téléchargement de Zig 0.13.0  ·  76 Mio','Downloading Zig 0.13.0  /  76 MB'),('Archive Zig non conforme. Réessaye le téléchargement.','Zig verification failed. Please retry.'),('Installation locale du compilateur','Installing the local compiler'),('Sélectionne ta copie européenne .3ds de 4 Gio, lisible par Clockwork.','Select your own untrimmed 4 GiB European .3ds file.'),('Identification de la cartouche','Identifying your cartridge'),('Cette version ne correspond à aucune des cinq éditions vérifiées.','This file does not match a supported European edition.'),('Lisez-moi.txt','Readme.txt'),('Lecture du code','Reading game code'),('Traduction des fonctions ARM','Translating ARM functions'),('Émission du code incomplète.','Code generation incomplete.'),('Compilation x64','Compiling x64'),(' fichiers',' files'),('15+done*78','15+done*10'),('94,"Assemblage de la version ','26,"Linking the game module for '),('objets.rsp','objects.rsp'),('jeu.dll','game.dll'),('Module incomplet.','Incomplete game module.'),('.ancien','.previous'),('internal static int Prepare(string input)','internal static int Prepare(string input,int language,int mode,bool launch)'),('    string module=Module(n);','''    if(language>=0 && language!=n)throw new IOException("This cartridge is "+labels[n]+". Select Automatic or choose a matching ROM.");
    string module=Module(n);'''),('    int n=Array.IndexOf(sums,Hash(file));','''    var fi=new FileInfo(file);
    string id=file+"|"+fi.Length+"|"+fi.LastWriteTimeUtc.Ticks;
    string record=Path.Combine(store,"Cartridge.txt");
    string[] info=File.Exists(record)?File.ReadAllLines(record):new string[0];
    int n=Array.IndexOf(sums,info.Length==2&&info[0]==id?info[1]:Hash(file));''')]:
 assert a in t,a
 t=t.replace(a,b)
(src/'Kit.cs').write_text(t+(src/'tail.txt').read_text('utf8'),encoding='utf8')
