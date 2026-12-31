"""Lettering of European cells. Controlled transcript on the boards of each edition."""
import unicodedata, re
import numpy as np
from PIL import Image,ImageChops,ImageDraw
from stamps import G,application,badge,mask,CHARBON,BLANC
from drawing import Art,grow
import results as repas

# The ascenders and lower-case baseline leave room for accents. Positions are
# expressed in character coordinates, independently of the atlas resolution.
def alphabets():
    for group,mark in [
        ('áéíóúÁÉÍÓÚ','M26 -16 L62 -37 L82 -22 L44 -5'),
        ('àèìòùÀÈÌÒÙ','M19 -23 L39 -37 L75 -15 L59 -5'),
        ('âêîôûÂÊÎÔÛ','M11 -16 L42 -36 L57 -36 L90 -16 L77 -4 L50 -17 L23 -4'),
        ('äëïöüÄËÏÖÜ','M13 -27 L40 -27 L40 -6 L13 -6 M60 -27 L87 -27 L87 -6 L60 -6'),
        ('ñÑ','M7 -14 C23 -41 37 -31 51 -24 Q69 -14 79 -32 L95 -20 C83 2 65 0 49 -9 Q28 -19 20 -4'),
        ('çÇ','M39 96 L66 96 C86 118 63 126 36 121 L33 109 Q60 116 39 96')]:
        for c in group:
            base=unicodedata.normalize('NFD',c)[0]
            ratio=.54 if base.isupper() else .83
            accent=re.sub(r'-\d+',lambda m:str(round(ratio*int(m[0]))),mark) if base.lower()!='c' else mark
            if base=='i':
                G[c]=(.32,'M22 18 L86 18 L87 100 L17 100 '+accent)
                continue
            width,path,*knock=G[base]
            G[c]=(width,path+' '+accent,*knock)
    G['¡']=(.31,'M15 98 L8 34 L89 34 L96 98 M10 1 L81 1 L87 23 L14 24')
    G['¿']=(.56,'M74 2 L75 21 L43 21 L42 1 M74 32 C78 60 41 59 41 71 Q45 85 78 71 L95 92 C52 112 4 99 5 72 C4 53 43 50 42 32')
    G['ß']=(.72,'M4 99 L4 35 C1 -10 87 -13 88 23 Q88 37 74 48 C112 58 102 104 42 96 L42 76 Q77 78 55 61 Q31 51 51 34 C74 16 32 12 35 40 L35 100')
    G[':']=(.23,'M0 10 L100 10 L100 39 L0 39 M0 66 L100 66 L100 95 L0 95')
    G['+']=(.68,'M32 0 L66 0 L66 35 L100 35 L100 69 L66 69 L66 99 L33 99 L33 69 L0 69 L0 35 L32 35')
    G[',']=(.26,'M3 73 L94 73 Q96 119 23 126 L11 116 L37 101 L3 101')
    G['’']=G["'"]
alphabets()

PAD={
 'fr':('Inventaire|Quêtes|Journal|Paramètres|Aide|Collections|Planques/Yo-kai|Médailles|'
       'Médallium|Invocation||Trophées|Yo-kai/Wanted|Contacts|Combat|Échange de/médailles|'
       'Météo|Musique|Films|Cercles/Yo-kai|KaiNet||MonNyan|Chasses/au trésor|Butin T'),
 'it':('Inventario|Missioni|Diario|Impostazioni|Guida|Collezione/di creature|Tane/Yo-kai|Medaglie|'
       'Medaglium|Evoca||Trofei|Yo-kai/Wanted|Contatti|Battaglie|Scambia/medaglie|'
       'Meteo|Musica|Filmati|Circoli/Yo-kai|KaiNet||MioNyan|Caccia/al tesoro|Tesori'),
 'de':('Inventar|Quests|Tagebuch|Einstell.|Hilfe|Gesammelte/Arten|Yo-kai-/Orte|Medaillen|'
       'Medallium|Beschwör.||Trophäen|Yo-Banditen|Kontakte|Kampf|Medaillen-/Tausch|'
       'Wetter|Musik|Filme|Yo-kai-/Kreise|KaiNet||Bau-’nen-/Nyan|Schatzsuchen|T-Dex'),
 'es':('Inventario|Misiones|Diario|Opciones|Ayuda|Colección/de fauna|Zonas/Yo-kai|Medallas|'
       'Medálium|Invocación||Trofeos|Yo-/delincuentes|Contactos|Combate|Intercambio/de medallas|'
       'Tiempo|Música|Vídeos|Círculos/Yo-kai|KaiNet||Crea-tu-nyan|Búsqueda/del tesoro|Antigüedades')
}
ACTIONS={
 'fr':('Retour|Choisir|Déplacer|Changer|Suivant|OK|Jouer|Action|Demander|Équiper|Utiliser|Nav.|Détails|Voir|Prendre photo|'
       'Rêve|Rêve 2|Normal|Biographie|Rêve 3|Bloquer|Retirer|Ouvrir|Échanger|Trier|Écouter|Favoris|Surnom|Retirer|Recettes|Réinit.|Rechercher|Arrêt|'
       'Rafraîchir liste|Valider|Déconnecter|Tourner|Charger|Relâcher|Essayer|Membres|Annuler|HASARD|Accepter|Ouaf !|Menu|Mettre|Annuler|Toucher|'
       'Retirer de l’équipe|À propos du transfert de données|Conditions/de recherche'),
 'it':('Esci|Scegli|Sposta|Cambia|Avanti|OK|Avvia|Azione|Richiedi|Equip.|Usa|Nav.|Dettagli|Guarda|Scatta|'
       'Sogno|Sogno 2|Normale|Biografia|Sogno 3|Blocca|Rimuovi|Apri|Scambia|Ordina|Ascolta|Preferiti|Soprannome|Rimuovi|Ricette|Reset|Cerca|Stop|'
       'Aggiorna lista|Completato!|Scollegati|Gira!|Carica|Rilascia|Suona|Compagni|Abbandona|CASUALE|Accetta|Abbaia!|Menu|Lascia|Stop|Premi|'
       'Rimuovi dal team|Informazioni sul trasferimento dati|Condizioni/di ricerca'),
 'de':('Zurück|Wählen|Bewegen|Wechseln|Vorwärts|OK|Spielen|Aktion|Lied wünschen|Ausrüst.|Nutzen|Nav.|Details|Ansehen|Foto|'
       'Traum|Traum 2|Normal|BIO|Traum 3|Blocken|Entfernen|Öffnen|Wechseln|Sortieren|Hör zu!|Favoriten|Spitzname|Entfernen|Rezept|Zurücksetzen|Suche|Stoppen|'
       'Liste/aktualisieren|Vollständig!|Verb. trennen|Drehen!|Aufladen|Ablassen|Klingeln|Mitglieder|Abbrechen|ZUFÄLLIG|Akzeptieren|Bell!|Menü|Ort|Stopp|Drücken|'
       'Vom Team entfernen|Über Datenübertragung|Suchkriterien'),
 'es':('Atrás|Elegir|Mover|Cambiar|Siguiente|Vale|Iniciar|Acción|Activar|Poner|Usar|Flecha|Detalles|Ver|Hacer foto|'
       'Sueño|Sueño 2|Normal|Ficha|Sueño 3|Bloquear|Quitar|Abrir|Intercambio|Ordenar|Escuchar|Prefe|Apodo|Quitar|Fórmula|Restablecer|Buscar|Parar|'
       'Renovar lista|¡Completado!|Desconectar|¡Gira!|Cargar|Extraer|Oír|Miembros|Anular|ALEATORIO|Aceptar|Ladrar|Menú|Dejar|Parar|Tocar|'
       'Cambiar|Sobre la transferencia de datos|Buscar/condiciones')
}
PLATS={
 'fr':('Trop faim !','Délicieux !','Score','bouchées','Éclats dorés','Extra','OK','COOL!',245,240),
 'it':('Che fame!','Che delizia!','Punteggio','bocconi',"Chicchi d'oro",'Extra','OK','BENE!',235,280),
 'es':('¡Qué hambre!','¡Qué rico!','Resultado','bocados','Pepitas de oro','Aciertos','¡Bien!','¡GUAY!',238,228),
 'de':('So hungrig!','Lecker!','Punktestand','Happen','Goldtropfen','Treffer','Okay','TOLL!',236,181)
}

def action(txt,w,h,longueur=None):
    cols=txt.split('/')
    multi=len(cols)>1
    hauteur=(h-4.8)/2 if multi else min(12.1,h-5.3)
    hauteur=min(hauteur,10.6) if max(map(len,cols))>12 else hauteur
    t=Art(w,h,14)
    lignes=[]
    for i,ligne in enumerate(cols):
        upper=any(c in 'ÁÉÓÀÈÜÖÄ' for c in ligne)
        if upper:hauteur=min(hauteur,11.1)
        em=sum(G[c][0] if c!=' ' else .23 for c in ligne)+.092*(len(ligne)-1)
        wd=min(w-5.2,em*hauteur*1.17) if not longueur else longueur
        y=(h-(len(cols)*hauteur+(len(cols)-1)*1.13))*.5+i*(hauteur+1.13)
        if upper:y+=.81
        lignes.append((ligne,((w-wd)*.5-.14,y,wd,hauteur)))
    return badge(t,lignes,rim=1.19 if multi or w/max(len(txt),1)<5.2 else 1.53)

def libelle_pad(lg,j):
    titles=PAD[lg].split('|')
    if len(titles)!=25:raise ValueError(lg)
    plain=[t for t in titles if t]
    if j>=44:
        return application(plain[-1],j==45)
    text=plain[j//2]
    selected=not (j%2)
    if '/' in text:
        t=Art(64,32,14)
        lines=[]
        for i,s in enumerate(text.split('/')):
            cap=any(c in 'ÁÉÓÀÈÜÖÄ' for c in s)
            h=(10.05 if selected else 9.91) - (1.49 if cap else 0.)
            width=min(52.62 if selected else 49.98,(h+1.12*cap)*sum(G[c][0]+.092 if c!=' ' else .322 for c in s))
            lines.append((s,(31.79-width*.5,4.78+i*12.23+(1.76 if cap else 0),width,h)))
        return badge(t,lines,selected)
    return application(text,selected)

def food(lg,j):
    a,b,c,d,e,f,g,h,u,v=PLATS[lg]
    if j<2:
        ok=bool(j)
        t=Art(364 if ok else 274,62 if ok else 63,10)
        label=b if ok else a
        w=v if ok else u
        offset=1.2 if any(q in 'éÉáí' for q in label) else 0
        m=mask(t,label,((t.image.width/t.k-w)/2,14.05+offset,w,33.6-offset),.112,wave=1.29)
        border=grow(m,4.35*t.k)
        t.glow(border,(255,246,153,176),4.37)
        t.glow(border,(255,250,151,179),2.57)
        t.paint(border,repas.ROUGE)
        t.paint(grow(m,1.77*t.k),(255,253,169))
        t.paint(m,(255,255,249))
        return t
    if j==2:return repas.libelle(63,32,c,(4.1,5.75,52.4,18.3),2.89,2.7)
    if j==3:return repas.libelle(59,31,d,(4.4,5.04,48.2,17.1),2.86,2.7)
    if j==4:
        t=Art(140,39,12)
        m=mask(t,e,(4.55,12.41 if lg=='fr' else 12,99,18.4),.088)
        m=ImageChops.lighter(m,mask(t,'×',(115.77,14.4,16.96,16.2),wave=0))
        rim=grow(m,2.9*t.k)
        t.paint(rim,(11,4,8,246),(2.65,2.8))
        t.paint(rim,repas.BORD)
        t.paint(m,repas.CLAIR)
        return t
    if j==5:return repas.libelle(34,18,d,(2.75,2.89,27.5,10.83),1.44,1.5)
    if j==6:return repas.libelle(66,24,f,(4.84,4.1,54.1,14.48),2.0,2.43)
    if j in (7,8):return repas.bulle(j==7,g if j==7 else h)
    raise ValueError(j)
