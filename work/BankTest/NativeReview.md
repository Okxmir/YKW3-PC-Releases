# Native bank counter UI (French)

Game reference in Nat2/menu.png via Common_SelectTalk_FadeEx. Control of SDL Windows rendering in single screen, without browser. The captures come from the game.

| Check | Original benchmark | Intervention | Verification |
|---|---|---|---|
| Buttons | Choice of game | Removal of custom SDL catalogue | ValidationNative/debut.png |
| Focus | Yellow and diamond pattern | Selection managed by the dialog script | ValidationNative/couleurs.png |
| Edges | HUD visible in Nat2/menu.png | Cut only at the counter | ValidationNative/bloque.png |
| Text | Font and center alignment | Formatting quantities in the game | ValidationNative/rouge.png |
| Back | Red button of the game | Exit action and return to Pad | ValidationNative/pad.png |

F8 and mouse input were tested on a copy of save slot 1. The native_audit.py script checked all four buildings without visiting them in game.
