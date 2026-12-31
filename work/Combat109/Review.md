# Combat HUD local verification

Baseline from French gameplay, Guard08Final2/combat.png and Base5/native.png. The release engine is 1.0.8. The local launcher is offline. The test scripts use a separate copy of the test progress and a prepared encounter. No test map or save is bundled into the engine.

| Check | Baseline | Updated |
| --- | --- | --- |
| Boss meter | Commands over the left gauge | Meter reserved through x=28 and command hitboxes start at x=32 in boss encounters |
| Action column | Four 65.8 × 19.5 labels | Four 55.5 × 16.5 labels using the live localized textures |
| Blaster | Present on the lower screen only | Native key cropped into its own frame above the four actions when available |
| Party | Grid width 75 and bench bottom y=200.14 | Grid width 65 and bench bottom y=185.5, with a continuous drag path |
| Enemy positions and HP | Original upper layer | Preserved with space above and below the smaller grid |

The in-game HUD is laid out on a 428 × 240 canvas. Real mouse input follows the window transform. On controller, the native side buttons have two rows on the left and either two or three on the right. The PC selection follows the visible column. The right stick and R3 still operate the touch pointer.

Run verify.ps1 locally to rebuild and replay both paths with the existing recorded layer data. Run probe.ps1 in a fresh test directory for interactive game captures. Replays use recorded geometry and test planes to verify hitboxes, overlap and input mapping, not image quality. Visual inspection uses real game screenshots.
