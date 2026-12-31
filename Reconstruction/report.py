"""Produces the French report based on measures of controlled executions."""
from pathlib import Path
import json,re
import numpy as np
from deliver import ROOT,PROOF,ecrire,digest
SRC=ROOT/'Reconstruction'

def nombre(value,precision=0):
    return f'{value:,.{precision}f}'.replace(',',' ').replace('.',',')
def temps(sec):
    m,s=divmod(round(sec),60)
    h,m=divmod(m,60)
    return (f'{h} h ' if h else '')+f'{m} min {s:02d} s'
def lire(nom):
    return json.loads((PROOF/(nom+'.json')).read_text('utf8'))

def tableau(verif,sessions):
    link={d['essai']:d['scenario'] for d in verif['resultats']}
    rows=[
        ('new-game','meal','Premier repas'),
        ('portraits','dialogue','Dialogue au café'),
        ('medallium-friend','observation','Medallium en 3D'),
        ('route','exploration','Trajet en ville'),
        ('battle-start','loupe','Recherche à la loupe'),
        ('battle-start','combat','Combat'),
    ]
    text=['| Séquence | Interpolation | Temps observé | Changements par seconde | Intervalle médian | Intervalle au 95ᵉ centile |',
          '| --- | --- | ---: | ---: | ---: | ---: |']
    for scenario,screen,title in rows:
        group=[r for r in sessions if link[r['essai']]==scenario]
        if not group:raise ValueError(scenario)
        for t in group:
            data=t['presentation']['ecrans'][screen]
            if not data or data['n']<10:raise ValueError(t['essai']+' '+screen)
            flag='Oui' if t['interpolation'] else 'Non'
            delay=data['intervalle_ms']
            text.append('| '+' | '.join([title,flag,nombre(data['duree_s'],1)+' s',
                        nombre(data['changements_s'],2),nombre(delay['mediane'],2)+' ms',nombre(delay['p95'],2)+' ms'])+' |')
    values=[window[3] for r in sessions if not r['interpolation'] for window in r['intervalles_300_vblanks']]
    if round(float(np.median(values)),3)!=verif['essais_normaux']['mediane']:raise ValueError('Median')
    text+=['',f"Sur {nombre(len(values))} tranches mesurées sans interpolation, la cadence médiane du jeu est de "
           f"**{nombre(np.median(values),2)} images par seconde**. Les cinématiques et écrans à d’autres cadences sont compris. "
           f"Le cinquième centile est à {nombre(np.percentile(values,5),2)} et le 95ᵉ à {nombre(np.percentile(values,95),2)} images par seconde. "
           f"Les essais ont relevé {sum(r['presentation']['echecs'] for r in sessions)} appel de présentation en échec."]
    return '\n'.join(text)

def delais_video():
    data=lire('films-jeu')
    rows=['| Flux | Instants reçus | Premier au dernier | Intervalle médian | 95ᵉ centile |',
          '| --- | ---: | ---: | ---: | ---: |']
    for name,r in data['essais'].items():
        clock=r['reception_yuv']
        if clock is None:
            rows.append('| '+name+' | Lecture partielle | — | — | — |')
            continue
        if clock['instants']!=data['cadences'][name]['instants'] or r['chronologie']['non_observees']:
            raise ValueError('Horodatage des flux '+name)
        rows.append('| '+' | '.join([name,nombre(clock['instants']),nombre(clock['duree_du_premier_au_dernier_s'],2)+' s',
                                     nombre(clock['mediane_ms'],2)+' ms',nombre(clock['p95_ms'],2)+' ms'])+' |')
    return '\n'.join(rows)

def musique():
    audio=lire('films-jeu')['essais']['yw3_evop_0003_eu']['musique_ouverture']
    if (audio['fenetres']!=170 or audio['frequence_hz']!=32728 or audio['secondes_par_canal']!=85
        or audio['variation_echantillons']>1 or audio['ecart_canaux_max_echantillons']>1 or audio['correlation_min']<0.98):
        raise ValueError('Mesure de la musique')
    sync=audio['synchronisation']
    lag=sync['ecart_mix_image_ms']
    if (sync['instants_identifies']<.95*sync['instants_possibles'] or sync['insertions_refusees'] or
        sync['recharges'] or max(abs(lag[k]) for k in ('p05','p95'))>85 or abs(sync['variation_entre_5s_ms'])>42):
        raise ValueError('Revoir la lecture continue et la synchronisation '+str(sync))
    shift=audio['variation_echantillons']
    channels=audio['ecart_canaux_max_echantillons']
    statement=('Le décalage entre la référence et le mix est resté constant à l’échantillon près sur les deux canaux.'
        if not shift and not channels else
        f"Variation de l’alignement de {shift} échantillon, écart maximal de {channels} échantillon entre les canaux.")
    return (f"Pour l’ouverture de la cartouche, une seconde de musique à la fois est comparée au mix du jeu, "
        f"avant la file d’attente audio de SDL. La référence provient de la piste stéréo décodée à {nombre(audio['frequence_hz'])} Hz. "
        f"Le seuil de −50 dBFS appliqué à la référence retient {audio['secondes_par_canal']} secondes entières par canal. "
        f"Sur les {audio['fenetres']} comparaisons, la corrélation normalisée minimale atteint {nombre(audio['correlation_min'],8)}. "
        f"{statement} Ce contrôle couvre la continuité de la musique dans le mix.\n\n"
        f"Pour {nombre(sync['instants_identifies'])} des {nombre(sync['instants_possibles'])} instants de ces mêmes secondes, "
        f"la première présentation d’une image identifiée est rapprochée du nombre d’échantillons sortis de la file SDL. "
        f"L’écart médian au temps vidéo nominal est de {nombre(lag['mediane'],1)} ms. Entre les 5ᵉ et 95ᵉ centiles, il va de "
        f"{nombre(lag['p05'],1)} à {nombre(lag['p95'],1)} ms. Une valeur négative indique un son en retard sur l’image. "
        f"Entre les cinq premières et les cinq dernières secondes analysées, la médiane varie de {nombre(sync['variation_entre_5s_ms'],1)} ms. "
        f"Sur {nombre(sync['paquets'])} paquets observés, aucun rejet et aucune remise en tampon. "
        "Ces mesures portent sur le logiciel. Le délai entre la dalle et les haut-parleurs n’a pas été mesuré.")

def videos(verification):
    proof=lire('films-jeu')
    if not proof['integral'] or proof['films']!=8 or proof['erreurs'] or any(
        r['sha256']!=verification['executable'] for r in proof['essais'].values()):
        raise ValueError('Videos and installed version')
    readings=lire('lecteur-variantes')
    extra=lire('etalonnage')
    if (proof['instants_source']!=26264 or readings['differences'] or readings['vues']!=extra['surfaces_directes']
        or not proof['variantes_lues'] or extra['reutilisations_approchees'] or readings['transferts']!=readings['vues']):
        raise ValueError('Plays on the game decoder')
    gaps=[]
    for name,r in proof['essais'].items():
        clock=r['chronologie']
        if clock['non_observees']:
            n=clock['non_observees']
            gaps.append(f"{name} ({nombre(n)} vues, soit {nombre(clock['instants_omis'])} instants complets)")
    note=('Les lectures en temps réel ont omis certaines vues dans les essais suivants. '+', '.join(gaps)+
          '. Ces vues sont présentes dans les archives HD et ont été testées séparément. La fluidité de la lecture en jeu peut varier sur ces passages.' if gaps else
          'Dans cette série, le décodeur a présenté toutes les vues attendues à l’étape de conversion. Le nombre d’images effectivement affichées peut varier avec les performances du PC.')
    return (f"- Le [passage par le décodeur du jeu](films-jeu.json) a contrôlé les huit flux, dont les deux génériques. "
            f"Les profils d’essai ont utilisé des lecteurs déjà présents dans le jeu. Seules les données vidéo ont été "
            f"substituées dans ces profils pour les six films extérieurs au démarrage. Ces essais ne vérifient pas leur "
            f"bande-son, leurs éventuelles paroles ou leur déclenchement dans le scénario. "
            f"Les {nombre(proof['lectures'])} lectures de surfaces HD ont toutes porté sur des images appartenant aux vidéos testées. "
            f"{note}\n"
            f"- Le [comparatif des deux décodeurs](etalonnage.json) a identifié des différences de pixels sur certaines images. "
            f"Les {nombre(extra['surfaces_directes'])} variantes HD dans les fichiers `.yvc` ont été recalculées depuis les plans YUV du jeu et "
            f"[contrôlées une par une hors ordre](lecteur-variantes.json). Les références de temps les associent au même instant du film. "
            f"Le décodeur a lu {nombre(proof['variantes_lues'])} surfaces de ces suppléments pendant les essais en temps réel. "
            + (f"Pour {nombre(proof['voisines'])} autres surfaces, le lecteur s’est appuyé sur la succession d’images et la proximité de luminance."
               if proof['voisines'] else "Aucune image n’a nécessité une sélection par simple ressemblance de luminance."))

def commandes():
    b=lire('instruments')
    a=lire('avis')
    p=lire('parcours')
    build=lire('liaison')['build']['yokaiwatch3.exe']['sha256']
    packs=lire('retouches-eu')
    if any(v['executable']!=build for v in (a,b,p)):
        raise ValueError('Version of Pad and Command Tests')
    editions={'fr','it','en','de','es'}
    if set(a['editions'])!=editions or set(b['editions'])!=editions or b['facteur_geometrique']!=.85:
        raise ValueError('Shortcut coverage')
    labels={'radar':'Radar','recherche':'Recherche','yo_kai_pad':'Yo-kai Pad','cadran':'Cadran'}
    lignes=['| Commande | Diamètre avant | Diamètre actuel |','| --- | ---: | ---: |']
    for k,label in labels.items():
        mesures=[d['mesures'][k] for d in b['editions'].values()]
        dimensions={(x['diametre_avant_px'],x['diametre_apres_px']) for x in mesures}
        if len(dimensions)!=1 or any(x['ecart_rvb_apres']<=1.2*x['ecart_rvb_avant'] for x in mesures):
            raise ValueError('Lecture des bords '+k)
        avant,apres=dimensions.pop()
        lignes.append(f'| {label} | {avant} px | {apres} px |')
    for lg in editions:
        hud=b['editions'][lg]
        ic=a['editions'][lg]
        affiche=ic['panneau']
        if (len(hud['actions'])!=4 or len(hud['captures'])!=6 or ic['composants_cadran']!=24
            or ic['pack']!=packs[lg]['sha256'] or len(ic['commandes'])!=7 or
            affiche['source']!=[56,56] or affiche['cible']!=[224,224] or
            [ic['controles'][k]['surligne'] for k in ('avis','spots','retour')]!=[True,False,True]):
            raise ValueError(lg+' commandes et affiche')
        rects={v['nom']:v for v in packs[lg]['instruments']['cellules']}
        for nom,c in ic['commandes'].items():
            if (rects[nom]['texture']!=c['planche'] or
                rects[nom]['rectangle']!=[4*c['x'],4*c['y'],c['largeur'],c['hauteur']]):
                raise ValueError('Zone de remplacement '+lg+' '+nom)
    parcours={'plan','news','medallium','battle-start','faces','clic'}
    if (set(p['essais'])!=parcours or any(not v['captures'] or v['edition']!=('en' if k=='clic' else 'fr')
            for k,v in p['essais'].items())):
        raise ValueError('Medallium and Dialogues')
    if len({r['panneau']['original_rgba'] for r in a['editions'].values()})!=1:
        raise ValueError('Origin of the poster Wanted')
    return '\n'.join(lignes)


def langues():
    v=lire('europe')
    dep=lire('separation')
    cine=lire('generiques-eu')
    voix=lire('voix-eu')
    ret=lire('retouches-eu')
    vulkan=lire('lecteur-eu')
    liste=lire('editions')
    order={'fr':'Français','en':'Anglais','it':'Italien','es':'Espagnol','de':'Allemand'}
    if (digest(ROOT/'YoKaiWatch3/Configurer.exe')!=v['configurateur']
        or digest(ROOT/'YoKaiWatch3/YoKaiWatch3.exe')!=v['binaire']
        or set(v['selection'])!=set(order)
        or set(v['essais'])!=set(order)-{'en'} or set(cine)!=set(order)-{'en'}
        or v['textures']!=vulkan['entrees_verifiees'] or not vulkan['toutes_les_entrees_lues']):
        raise ValueError('Proofs of editions')
    if (voix['executable']!=v['binaire'] or voix['canaux']!=2 or voix['hz']!=32728
        or voix['secondes_par_edition']!=19 or set(voix['lectures'])!=set(order)
        or any(t['meilleure_correspondance']!=lg or t['marge']<0.15 or t['moyenne']<.98
               or t['essai']!=('depart163' if lg=='en' else v['essais'][lg]['depart']['essai'])
               for lg,t in voix['lectures'].items())):
        raise ValueError('Comparison of multilingual tracks')
    corr=[r['moyenne'] for r in voix['lectures'].values()]
    autre=max(max(r['autres_moyennes'].values()) for r in voix['lectures'].values())
    rows=['| Édition | Code | Textures au total | Propres à cette édition | Zones retouchées | Pack à récupérer |',
          '| --- | --- | ---: | ---: | ---: | ---: |']
    for lg,label in order.items():
        s=liste[lg]
        pack=v['selection'][lg]
        gpu=vulkan['editions'][lg]
        if (s['produit']!=pack['produit'] or s['specifiques']+dep['textures']!=s['images']
            or s['images']!=gpu['sources'] or pack['octets']!=dep['complements'][lg]['octets']
            or ret[lg]['zones']!=gpu['zones'] or pack['fichiers']!=5 or gpu['ecarts_retour_vulkan']):
            raise ValueError(lg)
        if lg!='en' and (cine[lg]['jpeg_checked']!=cine[lg]['jpeg_decoded'] or cine[lg]['frames']!=7320 or
                         cine[lg]['variantes_decodees']!=v['essais'][lg]['ouverture']['cinema']['variantes']):
            raise ValueError(lg+' générique')
        rows.append('| '+' | '.join([label,s['produit'],nombre(s['images']),nombre(s['specifiques']),
                     nombre(ret[lg]['zones']),nombre(pack['octets']/2**30,2)+' Gio'])+' |')
    cases_pad=0
    for lg,ep in v['essais'].items():
        pad=ep['pad']['rendu_interface']
        diner=ep['depart']['rendu_interface']
        if (pad['cases_verifiees']!=48 or len(pad['planches_actives'])!=7
            or diner['raccords']['Nate']>=.09 or diner['pixels_titre']<=9000):
            raise ValueError('Interface de la version '+lg)
        cases_pad+=pad['cases_verifiees']
    depots=v['https_par_langue']
    if set(depots)!=set(order) or v['https']!=depots['en']:raise ValueError('Perimeter of HTTPS tests')
    for code,web in depots.items():
        if (web['origine']!='HTTPS sur 127.0.0.1' or web['langue']!=code or web['fichiers_verifies']!=5
            or web['requetes_autres_langues'] or web['octets']!=v['selection'][code]['octets'] or web['reprise']<=0
            or len(web['requetes'])!=6 or web['requetes'][1]!=['Traduction.yhd',web['reprise'],206]):
            raise ValueError('Serveur de test local '+code)
    plans=lire('cartes-eu')
    if (plans['executable']!=v['binaire'] or set(plans['editions'])!=set(order) or
        len({d['planche'] for d in plans['editions'].values()})!=len(order)):
        raise ValueError('Map of the city in the five editions')
    marge_titre=marge_contour=1920
    for lg,d in plans['editions'].items():
        vues=d['captures']
        if (d['edition']!=liste[lg]['produit'] or set(vues)!={'carte','grande','retour','bulle'} or
            vues['grande']['variation_quartier']<=14 or vues['retour']['variation_quartier']>=6 or
            any(r['lettres_xyxy']!=vues['carte']['lettres_xyxy'] for r in vues.values())):
            raise ValueError('Mouvement de la carte '+lg)
        marge_titre=min(marge_titre,vues['carte']['lettres_xyxy'][0])
        marge_contour=min(marge_contour,*(v['contour_xyxy'][0] for v in vues.values()))
    if marge_titre<12 or marge_contour<4:raise ValueError('City Wording')
    rep=lire('reparation')
    if (rep['configurateur']!=v['configurateur'] or rep['edition']!='fr' or rep['autre_langue_refusee']!='en' or
        rep['fichiers_verifies']!=5 or rep['fichiers_inchanges']!=4 or not rep['ecart_un_bit_refuse'] or
        not rep['ancien_fichier_sauvegarde'] or set(rep['fichiers_repares'])!={'Enseignes.yhp'}):
        raise ValueError('Repair after reject of wrong file')
    cycle=lire('bascule')
    etapes=cycle['passages']
    if (v['binaire']!=cycle['binaire'] or v['configurateur']!=cycle['configurateur']
        or {e['code'] for e in etapes}!=set(order) or etapes[0]['code']!=etapes[-1]['code']
        or not all((e['retour']==0 and e['programme_sans_argument'] and e['repertoire_source_vide']
                    and e['cache_inchange'] and e['sauvegardes_voisines_inchangees']
                    and e['textures_locales']==len(e['planches'])==6+int(e['premier_lancement'])
                    and e['produit']==liste[e['code']]['produit']
                    and set(e['images'])=={'titre','journal'}) for e in etapes)
        or etapes[-1]['premier_lancement']):
        raise ValueError('Registered language and offline reopening')
    suite=' → '.join(order[e['code']] for e in etapes)
    perf=v['lancements']
    nb=sum(x['jpeg_decoded'] for x in cine.values())
    var=sum(x['variantes_decodees'] for x in cine.values())
    fr, en = (perf[k]['chronologie_s'] for k in ('fr','en'))
    texte=(f"**Durée du lancement.** Dans les [essais du panneau](europe.json), le programme était déjà compilé et le socle présent. "
           f"Pour le français, la copie locale du pack et sa vérification se sont terminées au bout de {nombre(fr['pack'],1)} s. "
           f"Le titre a été capturé à {nombre(fr['titre'],1)} s et le journal à {nombre(fr['journal'],1)} s. "
           f"En anglais, avec le pack déjà installé, le titre a été capturé à {nombre(en['titre'],1)} s et le journal à {nombre(en['journal'],1)} s. "
           "Le chronomètre part du lancement de l’essai WPF. Ces durées incluent les écrans de démarrage et les commandes de test. "
           "Elles excluent l’extraction du ZIP et le contrôle de fin d’essai. Un téléchargement à distance dépend du débit disponible.\n\n"
           f"**Téléchargement à la demande.** Le panneau a récupéré les cinq packs dans cinq dossiers de test indépendants depuis un serveur HTTPS temporaire sur ce PC. "
           "Dans chaque essai, le transfert du premier fichier a été interrompu, puis repris au bon octet avec une réponse HTTP 206. "
           f"En français, la reprise a commencé après {nombre(depots['fr']['reprise'])} octets. "
           "Sur les 30 requêtes enregistrées, chacune visait exclusivement la langue sélectionnée. Les 25 fichiers obtenus ont été vérifiés par SHA-256. "
           "Le certificat de test était vérifié dans le seul processus de contrôle, sans modification de la confiance de Windows. "
           "Le test depuis le dossier local a aussi vérifié l’installation successive des cinq langues et la conservation des fichiers déjà présents.\n\n"
           "Dans un [essai de réparation](reparation.json) sur une copie de contrôle, le panneau a refusé la planche anglaise placée dans le dossier français, "
           "puis un exemplaire français de la bonne taille dont un bit avait changé. Une fois la source corrigée, "
           f"il a repris uniquement le fichier concerné ({nombre(rep['fichiers_repares']['Enseignes.yhp'])} octets), "
           "conservé l’ancien fichier en secours et vérifié les cinq fichiers du pack.\n\n"
           f"**Réouverture hors ligne.** Le [test de changement de langue](bascule.json) a suivi le parcours {suite}. "
           "Le profil isolé disposait des cinq packs et pointait vers un dossier source vide. Après chaque choix enregistré par le panneau, "
           "l’exécutable a été lancé sans argument. Six planches localisées ont été contrôlées à chaque ouverture, "
           "dont deux pour le titre et trois pour le journal. Le jeu en affiche une septième à la création du journal. "
           "Les fichiers HD et les sauvegardes des autres langues ont conservé leurs tailles, leurs dates de modification et leurs identifiants de fichier.\n\n"
           f"Le contrôle des {nombre(v['textures'])} entrées de texture a inclus les données communes une fois, les ressources spécifiques des cinq "
           "cartouches et les planches communes corrigées pour chaque langue. Le retour des pixels après lecture sur le GPU correspond au décodage de référence. "
           f"La [relecture des quatre génériques supplémentaires](generiques-eu.json) a décodé {nombre(nb)} JPEG et {nombre(var)} variantes. "
           "Pour chacun des quatre génériques, la lecture dans le moteur a reconnu les 7 320 images et les 260 vues du logo.\n\n"
           "En plus de la campagne anglaise, les essais français, italien, espagnol et allemand couvrent le titre, le journal, la saisie des noms, le repas et son résultat, "
           "le dialogue suivant et les applications du Yo-kai Pad. "
           f"Les contrôles ont vérifié {cases_pad} emplacements sur les six vues du Pad de chaque langue supplémentaire, sans chevauchement. "
           "Le test compare également le changement de page par les flèches et par les raccourcis. Les essais du Pad utilisent des copies de sauvegardes de développement dans des profils indépendants. "
           "Cette méthode ne transfère aucune partie du joueur. Les mesures stéréo confirment un signal dans les parcours enregistrés. "
           "Pour la scène de l’avion, la [comparaison des pistes](voix-eu.json) a porté sur les 19 premières secondes du fichier "
           "`ev01_0300`, enregistrées en stéréo avant la sortie du son sur le PC. Les cinq pistes bénéficient chacune de leur propre alignement. "
           f"La meilleure corrélation moyenne correspond toujours à la langue choisie, de {nombre(min(corr),4)} à {nombre(max(corr),5)}. "
           f"La meilleure valeur parmi les langues concurrentes est {nombre(autre,4)}. Ce test ne couvre pas toutes les répliques du jeu. "
           "\n\nSur la [carte dans les cinq éditions](cartes-eu.json), le titre reste à gauche sans changer de place au zoom. "
           f"Dans les 20 vues, les lettres gardent au moins {marge_titre} pixels de marge à gauche et le contour sombre au moins {marge_contour} pixels. "
           "Le test vérifie l’ouverture de la carte, un aller-retour du zoom, les commandes et le retour à l’exploration. "
           "Il couvre St. Peanutsburg, appelée [Pistachsburg en français](Images/ville-fr.png) et Arachidia en italien.\n\n"
           "Le [guide](../Guide.html) présente des captures du [Pad en français](Images/pad-fr.png), du [dialogue italien](Images/dialogue-it.png), "
           "du [résultat espagnol](Images/repas-es.png) et du [résultat allemand](Images/repas-de.png).")
    return '\n'.join(rows),texte

def main():
    report=(SRC/'report_template.md').read_text('utf8')
    v=lire('verification')
    mesures=lire('mesures')
    usage=lire('usage-final')
    if digest(ROOT/'YoKaiWatch3/YoKaiWatch3.exe')!=v['executable']:raise ValueError('Game Version')
    if [m['essai'] for m in mesures]!=[r['essai'] for r in v['resultats']]:raise ValueError('List of measures')
    places=lire('locations')
    if (digest(ROOT/'YoKaiWatch3/HD/interface.yhd')!=places['sha256']
        or (places['planches'],places['libelles_quartiers'],places['libelles_villes'],
            places['panneaux'],places['cellules_verifiees'],places['chaines_distinctes'],
            places['autres_planches_identiques'])!=(46,196,47,37,280,135,1302)
        or places['ecarts_hors_zone'] or places['ecarts_alpha']):raise ValueError('Names of cards')
    images=lire('controle-images')
    stat=images['total']
    if (stat['zstd'],stat['x4'],stat['x2'],stat['rgb_n'],stat['alpha_n'])!=(28334,25967,2367,28195,28334):
        raise ValueError('Counting texture packs')
    for f,metadata in images['archives'].items():
        if (ROOT/'YoKaiWatch3/HD'/f).stat().st_size!=metadata['bytes']:raise ValueError(f)
    fidelity=lire('fidelite')['groupes']
    if abs(fidelity['ensemble']['apres']['rgb']['moyenne']-stat['rgb_mae'])>0.00001:
        raise ValueError('Different measures campaign')
    details=fidelity['retouches']
    if (details['avant']['n'],details['apres']['n'])!=(3566,3566):raise ValueError('Retail pass')
    assets=lire('lecteur-textures')
    signs=lire('enseignes')
    if (digest(ROOT/'YoKaiWatch3/HD/Enseignes.yhp')!=signs['sha256'] or signs['ecarts_hors_zone']
        or not signs['atlas'] or len(signs['planches'])!=signs['atlas']
        or sum(len(s['zones']) for s in signs['planches'])!=signs['zones']
        or any(assets['enseignes'][k]!=signs[k] for k in ('atlas','zones','sha256'))):
        raise ValueError('Reading Signs')
    cinema=lire('lecteur-films')
    if (assets['crc32_identiques']!=28334 or assets['ecarts_retour_vulkan_octet_par_octet']
        or assets['legendes_medallium']['hors_zone'] or assets['legendes_relais']['hors_zone'] or cinema['differences'] or cinema['captures']!=32
        or cinema['reconnues']!=50508 or cinema['operations_ARMv6']!=25165824 or cinema['tests_SSE41']!=67108864
        or cinema['plans_gardes_et_reverifies']!=38389//31):raise ValueError('Controls of packages')
    pairs=lire('comparaisons')
    from documentation import COMPARAISONS
    if set(pairs)!=set(COMPARAISONS) or len(pairs)!=6 or not pairs['film']['surface_RGB8']:raise ValueError('Guide')
    for kind,pair in pairs.items():
        if pair['executable']!=v['executable'] or not pair['commandes_identiques'] or not pair['sources']:
            raise ValueError('Comparaison avec une ancienne version '+kind)
        if set(pair['captures'])!={'avec-'+kind,'sans-'+kind}:raise ValueError('Paires '+kind)
        for key,value in pair['captures'].items():
            if digest(ROOT/'YoKaiWatch3/Documentation/Images'/(key+'.png'))!=value:
                raise ValueError('Capture remplacée '+key)
    tested={r['scenario']:r for r in v['resultats']}
    precision=tested['precision']['precision']
    if (len(precision['points'])!=10 or precision['max_1080p_px']>=18 or
        len(tested['stopover']['stopover']['drapeaux'])!=8 or
        len(tested['targeting']['targeting']['mire'])!=6):
        raise ValueError('Pointer and wharf checks')
    current=usage['campagne']
    if (current['sha256']!=v['executable'] or current['essais']!=[m['essai'] for m in mesures] or
        current['a_verifier'] or any(e['a_verifier'] for e in usage['essais'])):
        raise ValueError('Parcours F10')
    portraits=lire('portraits')
    diag=signs['detail']
    if (portraits['octets']!=images['archives']['portraits.yhd']['bytes'] or portraits['ia']!=2335 or
        tuple(portraits[k] for k in ('atlas_recomposes','tuiles_expression','masques_joins','cadres_isoles','ouvertures'))!=(326,1402,623,336,73)
        or diag['polices']['nrm']['glyphes']!=diag['polices']['sml']['glyphes'] or diag['polices']['nrm']['glyphes']<170
        or diag['zones_interface']+diag['enseignes_et_lieux']!=signs['zones']):
        raise ValueError('Retouching the characters and interface')
    (fleche,)=[r['interface_hd']['fleche'] for r in v['resultats'] if r['scenario']=='faces']
    if fleche['captures']<25 or fleche['bord_min_px']<6 or fleche['amplitude_x_px']>=4:
        raise ValueError('Dialog marker')
    tableau_eu,essais_eu=langues()
    fields=dict(COMMANDES=commandes(),EDITION_EUROPE=tableau_eu,ESSAIS_EUROPE=essais_eu,MARQUEURS=nombre(fleche['captures']),MARGE=nombre(fleche['bord_min_px']),
        DEPLACEMENT=nombre(fleche['amplitude_x_px'],3),GLYPHES=nombre(diag['polices']['nrm']['glyphes']),ZONES_UI=nombre(diag['zones_interface']),
        ZONES_DECOR=nombre(diag['enseignes_et_lieux']),PORTRAITS=nombre(portraits['atlas_recomposes']),
        FRAGMENTS=nombre(portraits['tuiles_expression']),MASQUES_JOINTS=nombre(portraits['masques_joins']),
        CADRES_ISOLES=nombre(portraits['cadres_isoles']),OUVERTURES=nombre(portraits['ouvertures']),
        PLANCHES_LETTREES=nombre(signs['atlas']),ZONES_LETTREES=nombre(signs['zones']),
        ECART_LOUPE=nombre(precision['max_1080p_px'],2),VUES_FINALES=nombre(current['sources_statiques_rencontrees']),
        TAILLE_LETTRES=nombre(signs['octets']),TAILLE_HD=nombre(stat['bytes']),ECART_ALPHA=nombre(stat['alpha_mae'],2),
        ECART_RGB=nombre(stat['rgb_mae'],2),AVANT_HD=nombre(details['avant']['forts_ecarts']),
        APRES_HD=nombre(details['apres']['forts_ecarts']),ESSAIS_HD=nombre(len(usage['essais'])),VUES_HD=nombre(usage['sources_statiques_rencontrees']),
        MUSIQUE=musique(),LECTURE_DIRECTE=videos(v),TEMPS_VIDEO=delais_video(),SESSIONS=nombre(len(mesures)),DUREE=temps(v['duree_essais_s']),
        CAPTURES=nombre(v['captures']),ZONES=nombre(v['zones_bornees']),COPIES=nombre(v['copies_de_secours']),
        TABLEAU_PERF=tableau(v,mesures),INTERMEDIAIRES=nombre(v['images_intermediaires']),
        RAM=nombre(v['memoire_privee_Mio_max']),DUREE_SON=temps(v['secondes_son']))
    for k,value in fields.items():
        name='@@'+k+'@@'
        if report.count(name)!=1:raise ValueError(k)
        report=report.replace(name,value)
    if '@@' in report:raise ValueError('Field not provided')
    ecrire(SRC/'RAPPORT.md',report)
    print('Audited report',len(mesures),'lancements et',len(fields),'mesures regroupées')

if __name__=='__main__':main()
