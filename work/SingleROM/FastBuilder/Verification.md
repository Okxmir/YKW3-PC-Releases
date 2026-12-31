# PC Builder and Launcher

The portable package uses the C# / WPF graphics, audio and input controls of the private configuration panel. Builder.exe and Launcher.exe use the same executable with separate entry modes. The kit contains neither the cartridge nor the derived artwork. Build.ps1 rebuilds the two front ends. The pack-fast.py script requires an unused release filename.

## Visual review

The old form, new first run and launcher are captured under D:/YoKaiWatch3-1080p/Verifications/SingleROM/FastBuilder (before.png, Fresh/builder.png, launcher0.png through launcher4.png). The first inspection identified a truncated game title and Controls label. The corrected render shows both in full. An empty first run now requests a cartridge and shows Build game disabled. The French textures-only test disables the unavailable movie toggle. The Full HD preset is selected for new installs.

## Tests

- Inspected NCSD, NCCH, program ID and product code in all five cartridges and checked each file SHA-256. Rejected an invalid file without replacing LastGame.txt.
- Compiled the French x64 module using a cached Zig archive in 214.7 seconds. Reused the object cache during a second link. A cold cartridge check with an existing module took 3.19 seconds compared with 5.13 using the previous version.
- Verified byte-equivalent compression with padded, rectangular and transposed RGBA samples. Recreated two texture archives. All 16 French texture files matched, as did eight movie timelines and one rendered movie. Recovered launcher art and rendered all 25 Pad cells per language.
- Tested the settings save and restore flow. Smoke.ps1 ran the finished WPF build on a prepared test copy. Verified Explorer, Launcher.exe, Play and the 60 FPS switch. A full uncached HD run was not timed.
- Results.cpp links the actual layout objects against SDL3. 107 recorded regular reward frames selected the restored layout. This checks geometry and input targets, not a live playthrough.
- Verified all 87 entries covered by the ZIP manifest. The previous release is retained under FastBuilder/Before-Fast-Builder.zip.

