# Exploration HUD · 1920 × 1080

The user's three game screenshots define the reference. These are native SDL captures from isolated profiles, including one run with the engine extracted from the Windows ZIP. The browser cannot render this native game. Run `python work/HudUI/check.py` to recheck the recorded frames, key bindings and ZIP.

| Reference and problem | Change | Evidence |
| --- | --- | --- |
| Candy shifted when the player crossed its label. | Bind names to the streets instead of repelling them from moving markers. The arrow can cover letters briefly. Keep the edge constraint for long labels. | [Four successive views](MapFrames.png) |
| The three controls occupied the lower right. | Anchor the primary row below the clock, clear of the weather symbol. | [English](../essais/hudQA1/base.png) |
| The travel controls were missing. | Show both native sprites below the primary actions whenever available. | [French](../essais/hudKitFr/base.png) |
| Travel actions needed visible hit areas. | Connect each separate 39 × 39 target to the original action. | [Bicycle](../essais/hudQA1/bicycle.png) and [Mirapo](../essais/hudQA1/mirapo.png) |
| Hotkeys brought back the lower LCD. | Remove keyboard and gamepad layout shortcuts. Keep fullscreen, pointer controls and the in-game map. | [Stick click](../essais/hudQA1/stick.png) and [map](../essais/hudfr1/map.png) |
| Language changes could shift the buttons. | Use identical layout coordinates for localized artwork in all five releases. | [German](../essais/hudde1/base.png), [Italian](../essais/hudit1/base.png), [Spanish](../essais/hudes1/base.png) |

Keyboard shortcut removal was checked in source because the hidden profile ignores OS keydown events. The simulator also exercised Tab through the game input state and stick and touchpad clicks through SDL's virtual controller. No live desktop input was sent.
