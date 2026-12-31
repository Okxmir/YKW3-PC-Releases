## Local counter and native UI checks

Visual reference of the game in ../essais/menuKitFr/pad.png. The captures come from the SDL rendering of the game.
The test is on Windows as a single screen. There is no web page or mobile interface.

| Controlled point | Reference | Finding and correction | Capture |
| --- | --- | --- | --- |
| Title | Magenta Pad header | The outlined white title overlaps the dark banner | Validation/guichet.png |
| Icons | Game inventory | The indexes of the individual files did not coincide. Reading the coordinates of the original board | Validation/guichet.png |
| Grouping | One object per entry | Double offers are grouped in All | Validation/guichet.png |
| Wording | Full names | "password" was truncated. Text is measured without constraint before adjustment | Validation/guichet.png |
| Select | Orange yellow accent | The active frame remains visible at zero with a grey sign | Validation/limit.png |
| Back | Controls B and A on foot | The message of refusal is displayed in the center, outside of both commands | SacPlein/full.png |
| Backup | Journal of the first location | A second launch retains the zero-stock of the forbidden Fruit | Reload/blocked.png |

Quantities come from explicit allocation lines. They do not reproduce the 3DS history.
The counter menu loop was tested via a temporary entry from Yo-kai Pad into Bridge2.
This change in Pad test is missing from the Test file. The four NPCs were not searched manually.

