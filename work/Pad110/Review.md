# Local interface checks after 1.0.9

The reference images show the left card with empty space on the right, and the Pad logo on a separate cream tile. The new layout keeps the original title transparency, aligns the header with the top edge, preserves the watch rank, and places the counter between the title and currency.

- French, English, German, Italian and Spanish at 1920 × 1080. See Hudfr, HudEn3, Hudde, Hudit, Hudes. Each has p1, p2 and p3 from a separate session. The arrows no longer show parts of an adjacent label.
- Menu targets fit inside 428 × 240 logical coordinates. Shoulder and mouse navigation were covered in the staged sessions.
- Results use a complete 320 × 240 touch plane at 192 × 144 logical pixels, leaving the detail card and header visible. verify_ids.py checks all twelve game atlas IDs. check.cpp covers the full screen and 72 touch points per layout, with and without the foreground texture. Separate isolated atlas tests and captured combat traces passed.
- The French texture setup in storage_check.py reused 15 texture archives, refreshed the graphics archive, checked 16 reference hashes and released 5,034,008,617 temporary bytes. A second run reused the packs. archive_check.py confirmed a new installer was discarded while earlier downloads remained in place.
- check_movies.py compared optimized and standard JPEG encodes of 75 frames, including a sample from every localized opening. Decoded pixels matched. This measures a sample, not the complete movie library.
- The local offline test kit uses the French advanced profile, HD textures and original movies. Builder --prepare completed successfully. No public release.
- A live French run reached the failed-cleaning results after talking to the vacuum in the bedroom. Collect/actual.png, second.png, exitLoot.png, cancel.png, confirmed.png and last.png cover the item details, a mouse selection, cancelling, confirming and returning to exploration.
- Replayed seven result traces across six atlas variants and both renderer paths, including 72 hit points each, and 91 combat/Blaster controls. The final GPU change offsets only the three model textures drawn over the star backdrop during the initial animation. That initial offset was checked against traces, not visually replayed.
