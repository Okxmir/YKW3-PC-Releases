# Blasters T on mission

The Test launcher uses a copy of the French backup to bivouac. Its local profile disables HD updates and textures. Demo captures are taken with HD textures in the same dungeon.

| Controlled point | Evidence |
|---|---|
| Priority to play scene and PV | Before/feuille_late.png and Demo/face.png |
| Title of the legible card, place under the counter | Demo/face.png |
| Lower bar and change of leader | Demo/first.png, second.png and third.png |
| Actions A, X, Y, sonar, inventory and pause | Demo/jeu.log and Demo/*.zones |
| Group variant and messages | replay-results.txt, N1 recordings of both players |

The Replay test uses the graphical layers recorded with the real composition engine. It checks the active areas, the contacts in the center after rounded to heights of 720, 900, 1080, 1440 and 2160 pixels and the maintenance of controls during an attack. The source coordinates can contain infinite values outside the map. The live game makes a surface of 1920 × 1080.

## Validation of Version 1.0.15

- In co-op on a PC, two separate clients connected to the same mission by Supabase. The French host selected Local and the English player Online. Multi/Host and Multi/Join folders contain the catches after correction of the cat, including read3.png and chat.png.
- In solo, the fifth floor of Verrou Permu 1 was used to test Fatractor. Big/boss2.png à Big/boss6.png and Big/jeu.log Show the VP, actions and pause. The capture of the arrival precedes the movement of the message.
- After the last change, Replay.exe Controlled 159 scenes including nine fighting images from the fifth floor. The SDL rendering test of boss5.tsv checks the message area above the controls with a known color band. The encounter and co-op session were tested separately. The Amultime gauge was empty on the test of its touch zone.
- The update from the public archive 1.0.14 has loaded Launcher and Engine. Release115/Published contains the five files downloaded from the public version and verified.