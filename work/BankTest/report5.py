from pathlib import Path
lines=['# Tests locaux des guichets','', 'Versions de test Windows, écran unique. Les essais Direct démarrent sur le Journal 1 enregistré à la banque. Les autres utilisent un point de départ temporaire devant un employé. Interaction par A et retraits par A puis à la souris.','', '| Langue | Banque | Poste |','|---|---|---|']
for lang,bank,post in [('FR','DirectFR','PosteFR2'),('EN','BankEN2','PostEN'),('DE','BankDE','PostDE'),('IT','DirectIT','PosteIT'),('ES','DirectES','PosteES')]:
 for area in (bank,post):
  d=Path(area)
  text=(d/'Dernier-test.log').read_text(encoding="utf-8",errors="replace")
  assert 'F8' not in (d/'cmd').read_text()
  assert all(q in text for q in ['banque: debut','banque: retrait 0 79 -> 80','banque: offre 0 reste 0','banque: retrait 1 89 -> 90','banque: offre 1 reste 142','banque: fin','edition: '+lang.lower()]),area
  assert 'fatal:' not in text and 'interface: exploration' in text.split('banque: fin')[-1]
  assert all((d/(p+'.png')).exists() for p in ['desk','talk','coins','apres','retour'])
 print(lang,bank,post,'OK')
 lines.append(f'| {lang} | [Guichet]({bank}/desk.png) · [Retrait]({bank}/apres.png) | [Guichet]({post}/desk.png) · [Retrait]({post}/apres.png) |')
lines+=['','À chaque essai, le Fruit défendu passe de 79 à 80, son stock de 1 à 0. La Pièce rouge passe de 89 à 90 et son stock de 143 à 142. Le retour en exploration est consigné après chaque sortie.','', 'Les deux banques et les deux postes ont été couvertes sur l’ensemble des essais. Un guichet de banque et un guichet de poste ont été contrôlés par langue. Les 157 objets ont été contrôlés dans les données, dont un avec deux tailles de lot. Les tests de retrait en jeu couvrent deux objets.']
Path('CounterTests.md').write_text('\n'.join(lines),encoding='utf8')

