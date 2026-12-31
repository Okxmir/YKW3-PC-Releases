# Yo-kai Watch 3 Europe on Windows

## Purpose and user

On this PC, play with the PC panel in French and the English texts of the cartridge, from the European cartridge provided, keeping drawing, colors and texts. The updated directive requires a single 16:9 full width image by default. Divide the interactive elements of the lower screen into the scene and report the touch coordinates, including slides. The treatment should keep the lines thin and avoid bizarre contours.

## Constraint

- Use local copy 00040000001D6800 read-only. Keep upstream sources and backups. No data from the game.
- Isolate testing of player parts and other installations. Work in this folder. Keep space for Windows.
- Compile for x64, with related game functions in executable. Document compatibility services and GPU rendering. No use of external emulator.
- Use a WPF control panel in French and keep Clockwork's internal panel as an advanced tool. The rendering of the game remains native. The placement HTML page is only used to validate the direction of the interface. Do not modify the game translations.
- Focus on sharpness and respect for style. Keep the simulation pace and sound of the game. Make improvements deactivated.

## Order and evidence expected

1. Identify cartridge, tools and hardware. Check for decompression, segments and C generation by Clockwork.
2. Build binary with MSVC. Control its x64 header, related functions, booting and actual language of the cartridge.
3. Index archives and decode textures with the same conventions as the engine. Compare results with F10 captures. Measure duplicates, exclusions and errors.
4. Test on various examples, process resources by category on RTX, manage fonts separately and transparency. Control actual integration and memory.
5. Study the eight videos and conversion into play. Check for benchmark images and sound, synchronize improvements with the engine.
6. Check both screens, mouse, keyboard, backups, menus and game start. Measure the unique presentation in 1920 × 1080. Report test limits.
7. Prepare a local playable folder, documented reconstruction, private archive installation and verification report. Check the delivered files and integrity of the original.

## Decisions

Built-in 16:9 mode replaces the initial choice of superimposed screens. Preserving emergency access to full touch. The reference composition is in work/maquette/index.html. The map of the neighborhood is expected at the bottom left and the menu on the right. In combat, reserve the right at the grid and the left at the actions. Preserving the graphics of the cartridge, adapting the areas to the elements actually drawn and clearing the center. The reference page does not contain any file in the game. The English texts and voices of the ALZP cartridge have been checked with the French system language. The choice of sharpness factor is left to visual testing. The physical screen detected is 1920 × 1080. The 1080p replaces the old resolution targets. Adapt the factors of each resource to Full HD rendering. Pre-size tests remain development tests. Check especially the small letters, the contours of the buttons and the St. Peanutsburg aligned left. Install in YoKaiWatch3 on C and write the private ZIP on D in YoKaiWatch3-1080p, without ROM or backups.
