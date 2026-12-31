# Blasters T and D-Link validation

The reference is the user's supplied game and the three reported failures. The tests use isolated copies of the game profile. All captured views are native game output at 1920 × 1080.

| Reported problem | Reference | Render and fix |
| --- | --- | --- |
| Missing wheel and empty map buttons | First user screenshot | [Wheel](../essais/dlKitFr/wheel.png) replaces the street HUD only while choosing. |
| Drill or cleaner choices obscuring details | [Initial drill](../essais/dlA/drill3.png) | [Drill](../essais/dlKitFr/drill.png) and [cleaner](../essais/dlKitFr/cleanActual.png) isolate selection and information. |
| Team list obscuring camp | Third user screenshot and [reproduction](../essais/bt0/start.png) | [Camp](../essais/btKitFr2/start.png) keeps the actor and objective visible. |
| Departure choices obscuring stats | Second user screenshot | [Departure](../essais/btKitFr2/departure.png) keeps a live team panel and an independent list. |
| Quest preview and selections overlapping | [Original separate screens](../essais/btDual/go.png) | [Dungeon choice](../essais/btKitFr2/list.png) keeps both panels and a separate command row. |
| Inaccessible teammate portraits | [Original raid](../essais/btDual/play.png) | [First](../essais/btKitFr2/realfirst.png), [second](../essais/btKitFr2/realsecond.png) and [third](../essais/btKitFr2/realthird.png) verify a different ally on each mouse click. |
| Overlapping bag and pause controls | [Original storage](../essais/bt0/stock.png) | [Storage](../essais/btFinal/stock5.png) and [settings](../essais/btKitFr2/realsettings.png) have separate controls. |
| Team replacement in camp | Existing four-member team | [Replacement](../essais/btFinal/changed.png) shows the new member and recalculated level after confirmation. |

Run python work/BlastersUI/check.py from the workspace. The script compares the actual face atlas changes in each slot, checks the hit regions, screen size, layout modes and ZIP manifest. The English D-Link check uses build C. The final D build includes the additional camp message and storage fixes. French uses the extracted engine and an existing compiled module and HD pack. The camp and dungeon trials are offline. No full playthrough, co-op session or physical controller test was performed.
