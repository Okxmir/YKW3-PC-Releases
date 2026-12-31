# Rebuild Windows version in five languages

The installed game works without compilation. This guide concerns the local manufacture of another copy from the personal cartridge already readable. `Fabrication.zip` in a directory **nine**, short and inscriptible, for example `C:\Y3Fab`. Open PowerShell in this directory, at the same level as `FABRICATION.json`. Never extract this workshop on a game already installed.

To rebuild the multilingual program delivered, gather the five personal European images already legible, each in its file, into one folder without duplicates. `--editions` The program monitors internal identifiers and checks the fingerprints of cartridges before and after manufacture. Reference values are given in `Reconstruction/cartridges.py`.

| Choice | Code | Identifier | Package folder |
| --- | --- | --- | --- |
| French | ALZF | `00040000001D6900` | `fr` |
| English | ALZP | `00040000001D6800` | `en` |
| Italiano | ALZI | `00040000001D6B00` | `it` |
| Español | ALZS | `00040000001D6C00` | `es` |
| Deutsch | ALZD | `00040000001D6A00` | `de` |

The first argument refers to the English file ALZP of 4 Gio, which serves as a reference for identifying common elements. Its SHA-256 is the following.

```text
a886b1133d387dcda400f36572a8bc6ab7c25c6de253b9fc72f891769eda1994
```

The product code, textures and sequences of the game are reserved for personal use only. The workshop does not include any saved parts, copy of cartridge, extracting RomFS or generated C code file. Only the five editions of the table have been checked. `--editions` produces the English program alone. To play with the already compiled installation, only one cartridge corresponding to the chosen language is sufficient.

## Tools used

- Windows x64, Visual Studio with C++ desktop development, Windows SDK, MSVC x64, CMake and Ninja provided by Visual Studio. The panel is compiled with the C# and WPF compiler of .NET Framework 4.8.
- PowerShell and Python x64. The version used is 3.14.6. Install pind packages in an isolated environment. For the complete route, also include FFmpeg and FFprobe supporting Mobiclip and MOFLEX in PATH, a CUDA 12.8 and Vulkan compatible NVIDIA card, and a compatible driver.
- The adapted repository of [Clockwork](https://github.com/watchmakerers/clockwork) is in `work\sources\clockwork`. Its initial revision is `118cdcaee63d2f79b1ee36e2908eb8911e776f04`. The x64 generation tools `ctrx.exe` and `recomp.exe` Windows distribution are included with their fingerprints. [vcpkg](https://github.com/microsoft/vcpkg) the revision `41536654189961b6bf8ff603207f7efc2cf98ca3`.
- Without cache, provide Git and network access for dependencies. The only automatic downloads concern tools, libraries and models. The cartridge paths are processed locally. `dependencies.py` gives the versions, addresses and prints of the tools and model [Real-ESRGAN NCNN](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan).
- Provide about 20 Gio of margin for the code and its dependencies. To recalculate everything in five languages, reserve at least 128 Gio free on a NTFS volume in addition to the cartridges, and preferably 160 Gio with the caches vcpkg and CUDA. For the English route alone, provide about 100 Gio. L-archive of installation with the common base requires about 35 Gio extra.

## Prepare and then monitor

Adapt only the first line to the actual location of the personal file. These commands run from the root of the decompressed workshop.

```powershell
$rom = (Get-Item -LiteralPath 'C:\Jeux\Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds').FullName
$editions = Split-Path -LiteralPath $rom
python -m venv .venv
$py = (Resolve-Path '.venv\Scripts\python.exe').Path
& $py -m pip install -r .\Reconstruction\requirements.txt
& $py .\Reconstruction\rebuild.py $rom --editions $editions --verifier
```

The control reads the manufacturing files and compares their fingerprints to `FABRICATION.json`. It checks the cartridge and both tools. It does not compile anything. Full control of the workshop files is relevant before a voluntary modification of the sources.

## Choose a build configuration

**Windows code only**This is the short route to test rendering or command changes. The already calculated HD packs can be used separately. The short route omits the configurator and, without `--esrgan`, the icon taken from the game.

```powershell
& $py .\Reconstruction\rebuild.py $rom --editions $editions --taches 7
```

**Game, textures, films and configurator**. Run this variant from a blank workshop. It includes controls of all packs. The official weight `realesr-animevideov3-x4.bin` is read offline with PyTorch CUDA. The detail correction pass uses the versioned selection `fidelity.txt`.

```powershell
& $py .\Reconstruction\rebuild.py $rom --editions $editions --complet --taches 7
```

To reuse a vcpkg tree already ready with the x64 libraries of the project, add `--vcpkg 'C:\Chemin\vcpkg'`. To avoid downloading NCNN, add `--esrgan 'C:\Chemin\realesrgan-ncnn-vulkan-20220424-windows.zip'`. With `--complet`, `--python-cuda 'C:\Chemin\Scripts\python.exe'` selects a Python that contains the modules specified in `requirements.txt` and PyTorch CUDA. Otherwise, the script prepares a Python CUDA environment in the workshop.

1. `ctrx` reads the segments and `recomp emit` produces functions C in `work\genere`. CMake generates target x64 `yw3_eur`. Controls of `deliver.py` compare the declared symbols to the MSVC link editing map and check executable dependencies.
2. In full mode, `inventory.py`, `extract.py` and `fingerprints.py` index archives and images, including detail levels. `movies.py` establishes the correspondence with the YUV images of the game.
3. `textures.py` and `cutscenes.py` make the packs. `expressions.py` uses the tops and clues of the game to gather each expression and its portrait before processing. The pieces then find their location in the texture. For place names, `locations.py` re-reads the NTTC01 tables of the cartridge and reuses the enlarged font. Names and coordinates recorded on the 46 boards are recorded in `scenarios/locations.json`. The script `check_locations.py` Check the 280 cells in the pack. `--reference` followed by the path of an elder `interface.yhd` produced before the lettering, it also checks all the pixels of the boards concerned, the alpha and the other 1,302 boards. `signs.py` then prepare `HD/Enseignes.yhp` from the 14 packs. The layout and layout data are in `labels.py`. Pixels are arranged according to the GPU reading order. Each field contains CRC32 check sums before and after correction. `check_textures.py` re-writes this composition in Python and compares the bytes to the return of the graphic card. `timeline.py` produces the video search tables. `verify.py --integral` reread the data. `video_capture.py` Then submit the five variant streams to players in silent profiles. `calibration.py` requires a complete follow-up, ordered and bounded by the signatures expected. It compares plans Y, U and V separately. `variants.py` recalculates JPEG from the bytes of the game decoder. When signatures differ, each version has its own HD image. `film_matches.inc` link their positions in the film. A new compilation takes up this table and `check_variants.py` Checks transfers. `illustrations.py` and `configure.ps1` prepare the Windows panel.
4. For the multilingual target, `multilingual_core.py` control 38,741 functions per edition. The 38,738 identical functions are shared. The executable chooses the other three functions according to the cartridge identifier. `editions.py`, `localized_movies.py` and `check_editions.py` separate local data. `split.py` sort out the 26,122 common entries and resources for each edition. `language_roles.py` combines the internal names of boards. `eu_adjustments.py` reapply the localized tracks. The preparation of the Wanted poster uses `original_notice.py`. It cuts the 56-pixel square of the Pad's initial board and then expands with Lanczos in premultipled alpha. For all four commands under exploration, `integrate_instruments.py --publier` reread the 1× cells of each edition with `instruments.py`. The filter `resampling.py` The title of the Medallium is composed separately. `check_notice.py` compares the decompressed content to the recalculated pixels from the original cells and checks the application in Pad captures. `check_instruments.py` Controls the dimensions and actions in the five editions. These controls are based on test sessions, whose raw logs remain in the verification folder. Previous layers are kept in the folder `work/langues/avant-instruments` to allow this step to be repeated. `openings.py` controls generics, then `catalog.py` produces the catalogue of sizes and prints before the panel is compiled.
5. The executable result is in `YoKaiWatch3`. To start the rebuilt version, place its folder next to the cartridge or indicate its path in the configurator. Avoid mixing files from two versions. If another workshop has been interrupted, keep its contents and resume in a new folder.

## Prepare a single language to play

Complete manufacturing puts the base in `YoKaiWatch3\HD\Commun` and the local deposit in `Packs`. The development folder keeps the original English package produced. The private ZIP only takes the base. The panel copies the five files of the selected subfolder in `HD\Langues` and controls their SHA-256. To move only one language with the ZIP, copy `Packs\Catalogue-HD.txt` and the desired subfolder at the same relative location. In French for example, keep `Packs\fr`. Keep the cartridge and backups separate from these files.

The panel also accepts a private HTTPS source. `Packs`, respond directly to GET requests and serve bytes without transformation. A partial response in accordance with `Range` A complete answer will get this file back from the beginning. The string does not send anything to a server. A local folder is enough.

## Recompile GPU programs if necessary

The workshop already contains the five SPIR-V modules of the version delivered in `shaders.inc`. The normal compilation uses them again. To control their content after a change of `runtime\src\video\gpu\shaders`, use `glslc.exe` de [Shaderc](https://github.com/google/shaderc). The script applies `-O --target-env=vulkan1.0` and also regenerates the depth variant. The control below awaits the same binary output, which can vary depending on the version of the compiler and its dependencies.

```powershell
& $py .\Reconstruction\shaders.py --glslc 'C:\Outils\glslc.exe' --verifier
```

To incorporate intentional modification of GLSL sources, restart without `--verifier`, then recompile the target `jeu` with `compilation.ps1`. The script keeps a copy of the previous file in `work\originaux`.

## Verify a build

Trials use their own profile. By default they write in `work\essais`. To choose another volume, assign to `$env:YKW3_ESSAIS` the absolute path of an existing test folder before running commands. Avoid junctions and names already used in one of the two folders. To try the new keyless part sent to Windows desktop, adjust ID `essai01` if it already exists.

```powershell
& $py .\Reconstruction\trial.py essai01 --rom $rom --exe .\YoKaiWatch3\YoKaiWatch3.exe --packs .\YoKaiWatch3\HD --large --unique --f10 --securite --duree 600 --scenario nouvelle-partie
& $py .\Reconstruction\measurements.py essai01 --sortie .\rapports\essai01.json
& $py .\Reconstruction\f10_report.py essai01 --sortie .\rapports\textures01.json
```

The scenario starts with a blank profile. The sound collected is in `work\essais\essai01\jeu.wav`. The images, tactile rectangles and layers of each capture are kept in the same folder. Examine the catches and logs. A normal process end alone does not validate a scene or victory. Other sequences of `scenarios` for development and require a test part already placed in the right place, taken up by `--reprendre nomDuProfil`. The encounters and their gestures may vary. No test backup is delivered.

To replay texture and video controls after complete manufacturing, keep `YKW3_VCPKG` Set for this PowerShell session if the vcpkg tree is external. The first program recalculates identifiers from original tiles, compares each byte of native decoding to NumPy and controls the return of pixels after sending to the Vulkan GPU. Film control reads all streams and calls the native player. It does not replace a scenario path.

```powershell
$env:YKW3_PYTHON = $py
& .\Reconstruction\compilation.ps1 -Cible textures -Taches 7
& $py .\Reconstruction\check_textures.py textures01 --integral --taches 4
& .\Reconstruction\compilation.ps1 -Cible films -Taches 7
& $py .\Reconstruction\check_movies.py films01 --integral --captures 4 --calibrer essai01
```

The reference collection of `yw3_eved_0100` at 60 views per second uses a half-speed measurement mode. This option requires raw tell-tales, a test backrest, control controls and silent mode. The timed reading series excludes this option. If the decoder omits a view when collecting, keep logs and repeat collection in new profiles. The five commands, the data footprint and the sequence of signatures are controllable in the folder `work`. The collection script accepts another prefix and `--relire` Re-use existing surveys.

```powershell
& $cuda .\Reconstruction\video_capture.py $rom --prefixe nouvellesVues --integrer
& .\Reconstruction\compilation.ps1 -Cible jeu -Taches 7
& .\Reconstruction\compilation.ps1 -Cible films -Taches 7
& $py .\Reconstruction\check_variants.py variantes02 --calibrer nouvellesVues1
& $py .\Reconstruction\deliver.py
```

Here, `$cuda` represents the Python path equipped with PyTorch CUDA, for example `.\work\outils\ia\Scripts\python.exe`. Monitoring `check_variants.py` reads the surfaces in an independent order. `.yvc` are placed in `YoKaiWatch3\HD`, next to the archives `.yhv` and tables `.yht` of the same name.

An additional control moves the flows at normal speed through the two boot drives of the recompiled program. The two short clips pass through the reader of the logo, the others through the opening. Place a personal copy of the image in the workshop, next to the folder of the reconstructed game. The game must find its cartridge from its default settings. For six sequences, only the temporary trial profile reads another video file. The sound and the opening texts are not suitable for these scenes. This check checks the video associations, playback and return to the title. Allow about 20 minutes and a new prefix for each trial.

```powershell
& $py .\Reconstruction\game_movies.py --dossier lecteur01
& $py .\Reconstruction\game_movies.py --dossier lecteur01 --relire
```

The opening test also checks the original music. The BCSTM track is decoded in memory by FFmpeg. The program mix is compared to the two channels of the track before any output on a device. To control the calculation on a known signal then reread the only recording of the opening, launch

```powershell
& $py .\Reconstruction\check_audio.py --autocontrole --essai lecteur01-1
```

From a multilingual workshop with the French pack installed, we can examine the catalogue with `python .\YoKaiWatch3\Outils\addons.py --langue fr`. The tool F10 searches for matches in the fourteen common files and in the file only `Traduction.yhd` Without any explicit argument, he reads the last edition recorded in the profile.

On a complete manufacture with `--editions`, the following operations are independent of the personal part. They use the result of separation and already calculated retouches. The last command requires the Python module `cryptography` in the verification environment. It is used to create a strictly local temporary certificate. The delivered panel does not depend on this module. HTTPS control uses about 4 Gio for the test copy, does not add any certificates to Windows and only listens on `127.0.0.1`.

```powershell
& $py .\Reconstruction\eu_common.py
& $py .\Reconstruction\check_eu_packs.py lecteur01 fr it es de en --taches 2
& $py .\Reconstruction\check_credits.py
& $py .\Reconstruction\check_https.py transfert01 --editions $editions --langue fr
```

The HTTPS test requires the five legible copies to ensure that the choice remains exclusive. `--langue` accept `en`, `fr`, `it`, `es` ou `de`. To repeat the control with another edition, also changes the name `transfert01` and keeps about 4 Gio free per test, in addition to the margin of 8 Gio. Each trial transfers five files, interrupts the first one then controls HTTP 206 recovery and the five prints. `https.json` must indicate zero query to another language.

The test of common files also checks that the English entries retain their compressed data. The texture drive compares decoding and the content returned by Vulkan. Common files are controlled in full when passing into English. The passage in each other language controls its files and the retouched common boards for this language. `--integral` repeats the common part at each passage.

Two additional exercises use the compiled configurator. On a NTFS volume, they create new profiles in `work\essais`. The large files already made in `work\langues\separes` The repair test is read by physical links of the same volume. Use a new trial name for each campaign. The repair test successively presents another language, a file of the correct size with a modified bit and the original file. It then controls the five prints and the backup copy.

```powershell
& $py .\Reconstruction\check_repair.py reprise01 --editions $editions
& $py .\Reconstruction\check_switching.py choix01 --editions $editions --preparer
& $py .\Reconstruction\check_switching.py choix01 --editions $editions
```

The language change test first checks the five packs without downloading anything. It directs the panel to an empty local folder and records each language in the isolated profile. Then, it launches the game without passing it from path or language to argument. The tracks must show the right text boards to the title and newspaper. The last passage returns to the original edition. Add `--serie bis` to the check order to repeat this course on the same cache with separate logs.

The scripts `differences.py`, `fidelity.py` and `typography.py` used to compare multiple campaigns or experiment with variants. The delivery tools of the private version, including `package_build.py`The report's readable version of the report is produced by `playback.py` uses `ConvertFrom-Markdown` In PowerShell 7. The result works offline with the installation files. The game guide explains how to handle complements captured by F10.

## Reproducibility limits

Controls are about resources, symbols and behavior. Compiler versions, time-settings, card used and libraries can change the final fingerprints. The controls of the delivered ZIP apply to the installation that accompanies it. Remake a development version does not change a private installation that resides in another folder.
