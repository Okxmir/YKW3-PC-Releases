YO-KAI WATCH 3  /  PC BUILDER
European editions  |  Windows x64  |  1920 x 1080  |  Single screen

Getting started

1. Extract the whole ZIP to a short, writable folder such as D:\Games\Y3.
   Keep the files together. Use a local NTFS drive and leave room for
   your cartridge, game files, tools and temporary workspace. Hover
   over the size in Builder for the HD free-space check.
2. Run Builder.exe and drop your own untrimmed European .3ds file on
   the window. Keep this file available for play. The title ID and
   product code identify the edition, regardless of the file name.
3. Choose Full HD for textures and movies, Textures only to keep the
   original movies, or Original to skip the graphics build.
4. Click Build game. Code compilation, tool downloads and HD processing
   can run in parallel. Settings lets you configure the game while you
   wait. Save and close Settings to apply your choices at completion.
5. The builder opens your installation folder and Launcher.exe.
   Click Play when ready. F11 toggles fullscreen. Use Launcher.exe
   for future sessions. 60 FPS interpolation is enabled by default.
   This smooths eligible scenes and does not change game speed.

Launcher.exe uses the PC settings panel in English. When HD graphics
are installed, it loads the title artwork from your own local packs.
The original graphics mode uses a built-in watch illustration instead.
Choose Game > Open Builder to add movies or change cartridge.

The elapsed timer counts the actual time since you clicked Build game.
Time remaining is a live estimate. It uses measured throughput and skips
completed packs. Download remaining covers transfers only. The estimate
can change with GPU load, scene complexity and disk speed. Calculating
means there is not enough data yet. Keep the builder open until Launcher
opens, including while it links code or verifies the final files.

Online play (beta)

Use the same public build as your partner. Start the game from Launcher.exe.
In Blasters T, choose the distant option for online co-op. Local camp
play remains local. In Medal Swap and friendly battles, both Local and
Online use the Internet and share a public player list for that activity.
One player creates a session. The other selects it in the game's list.
Press X to refresh if the host is missing. Check the name and the medals
before accepting. Ranked play and Nintendo friend accounts are unavailable.

This community service uses Supabase Realtime. Other participants on the
same channel can see player names and receive game traffic, including party
and trade information. Player identities are not verified. Avoid personal
information in names. Use trusted partners and back up your saves before
trading. Offline.txt controls update checks only.

Automatic updates

On normal startup, Launcher.exe and Builder.exe check the latest release
at https://github.com/Okxmir/YKW3-PC-Releases. The window title shows
the installed version. If a newer signed release is available, the app
downloads only the changed groups (Launcher, Engine or Tools), verifies
the files and restarts. Keep the folder writable. Avoid starting another
copy during the update. No background service or GitHub account is needed.

Automatic updates leave saves, settings, compiled modules, movies and HD
packs in place. They do not regenerate existing graphics. No ROM path,
save or language is sent to GitHub. Offline startup uses the installed
version. See Data\Updates.log for errors. To disable online checks, create
an empty Data\Offline.txt file. Remove it to resume automatic checks.

Upgrading from an older PC Builder folder

Close the game and the old configurator. Extract the complete ZIP into
the same folder and replace matching tool files. Keep Data, Runtime
and Assets. Start Launcher.exe. If no game is configured yet, it opens
the builder. Finished assets and saved settings are reused.

The 23 application cells and two indicators on the Yo-kai Pad use a
separate 4x filter based on the original cartridge pixels. Local edge
contrast is adjusted for 1080p. Text labels keep the installed language.

Exploration

Look below the watch for available actions. Radar, Search or D-Link,
and the Yo-kai Pad occupy the first row. Pocket Mirapo and Bicycle
appear below when available. Use the Map button beside the mini-map
to view the larger map. Tab and stick clicks no longer switch layouts.
F11 still toggles fullscreen.

D-Link and Blasters T

Click D-Link or press Y to open the tool wheel. Click a tool to use it,
or choose with the directional pad and confirm with A. B goes back.

In camp the team stays beside the play area. Talk to the team attendant
to change members. The left pane shows the selected member or mission.
Use the right pane to browse and choose. During a raid, click one of
the three portraits at the bottom to control that ally. The right stick
moves the pointer and clicking it selects. The game controls which
actions are available. The bag is beside the portraits. Start pauses.

Inventory

Open Inventory from the Yo-kai Pad. The left card shows the highlighted
item and its effects. Use L/R to switch categories and Y to change the
sort order. The item list scrolls horizontally. Select an item with A
or return with B. When choosing a recipient, the party list replaces
the grid and the item details stay visible.

Mirapo and Yo-kai Pad apps

The left side shows the destination, forecast, clue or journal page.
Choose a destination or card on the right. Use L/R to switch tabs in
Mirapo, Quests and Yo-kai Spots. X switches weather reports. The active
commands appear at the bottom of the screen.

Supported cartridges

English    ALZP          French     ALZF          German     ALZD
Italian    ALZI          Spanish    ALZS

The launcher is in English. Game text, voice and localized graphics follow
your cartridge. A different language needs its matching edition. The tool
checks the 4 GiB source against the five supported file hashes before
building. Keep your ROM unchanged. One supported file is enough.

Requirements

Windows 10 or 11 x64, .NET Framework 4.8, Windows tar.exe, a Vulkan driver
and Internet for the first setup. An SSD, 16 GB of RAM or more and an
NVIDIA GPU with a current CUDA 12.8 compatible driver are recommended.
The CPU fallback is much slower. First setup downloads up to about 3 GB
of tools and model data. No separate Python or compiler setup is needed.
The game does not need the rendering model while you play.

Storage

Builder estimates about 14.4 GB for a new textures-only pack or
38.7 GB with HD movies for one edition. HD assets are generated on
your PC. The final size varies with compression. Installed packs
show the actual combined file sizes for the selected mode and edition.
An older pack may use more space. Switching modes does not delete it.

The HD check uses the reference sizes of files still missing plus
6 GiB of working space. For a fresh build this is about 23.3 GB for
textures or 47.8 GB with movies. These are check thresholds, not peak
usage. Allow more space for tools, temporary files and your cartridge.
The launcher uses decimal GB (1,000,000,000 bytes).

Full HD keeps 4:4:4 color
and the original HD frame size. The builder optimizes JPEG coding
without changing the image quality. New builds release temporary
extraction files after pack verification and discard newly downloaded
dependency archives after installation. Existing work folders and
previously cached installers are left alone. Updating does not recompress
your existing packs or require a new build.

How it works

The kit contains tools and processing instructions. Your ROM stays on
your PC. No game files are fetched from a texture server. The renderer
builds common assets once, then only your edition's graphics. Graphics
are upscaled from your own copy. The reference pipeline uses Real-ESRGAN
for selected artwork and movies and separate filters for masks, text and
protected HUD regions. Output can vary with GPU, drivers and CPU fallback.
Full HD describes the target display. Texture sizes depend on the source.

HD textures only skips the movie build. Original game assets skips HD
processing. Finished packs are reused. Restart after an interruption to
resume from completed packs. Movie processing can start temporary engine
sessions in a separate profile to read frames. Leave these sessions alone.

Troubleshooting

Build log opens Data\Build.log. Data also holds saves, settings,
local paths and generated code. Assets contains the generated HD packs.
The Data folder records SHA-256 comparisons in the language receipt.
A local render indicates a difference from the reference file. It does
not certify pixel identity. Keep your Data, Runtime and Assets private.
Share only the original ZIP. Back up your saves before changing installs.

This is a community test build. Full playthroughs and all hardware
combinations have not been verified. See Licenses for acknowledgments.
