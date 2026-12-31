# Inventory at 1920 × 1080

The game produced the captures using isolated save copies and its own control interface. The old layout can be seen in [the original run](../essais/bagProbe/feuille_bag.png). The French run uses Engine.exe from the extracted Builder archive, its previously compiled French module and the existing complete French HD packs.

| Problem in the previous layout | Correction and evidence |
| --- | --- |
| The generic centered touch screen covered the item description. | Identify the localized category strip and item card together. [English inventory](../essais/bagEn3/bag.png) |
| The grid obscured the larger 64 × 64 illustration. | Keep the original detail draws visible at left. The 32 × 32 thumbnails stay in the grid. [French selection](../essais/bagfrKitFull/next.png) |
| A second title ribbon appeared over the first. | Extract the live name and sort indicator into the existing header. [German sorting](../essais/bagdeVerified/sort.png) |
| Spare columns leaked partial items and NEW labels. | Clip the scrolling sprites to the six visible columns and retain both navigation arrows. [Italian scrolling](../essais/bagitVerified/page.png) |
| The bottom controls were cut off. | Display full control capsules with separate hit zones. [French inventory](../essais/bagfrKitFull/bag.png) |
| The recipient list hid the effects. | Replace only the right column when choosing the recipient. [Use item](../essais/bagfrKitFull/use.png) |
| The equipment screen hid stat comparisons. | Fit the full comparison and party selection side by side. [Equipment](../essais/bagEn3/equipNext.png) |

Run `python work/InventoryUI/check.py` from the workspace for frame dimensions, layout and hit area checks on saved captures and the ZIP manifest check. These tests cover the recorded scenes, not every possible item, save or translation. No source artwork was regenerated. The installer and the local Configurer.exe both launch separate engine executables.
