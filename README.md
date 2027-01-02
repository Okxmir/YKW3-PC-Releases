# YKW3-PC 1.0.40 • Source code

**Credit required. If you use, modify, or redistribute this project or any part of my work, please credit Okami ([@Okxmir](https://github.com/Okxmir)) and link to [YKW3-PC](https://github.com/Okxmir/YKW3-PC-Releases). Keep this credit visible in your README and in the credits of any application you distribute.**

This request covers my contributions. Retain all original copyright and license notices for Clockwork, third-party libraries and other contributors. The game and its assets belong to their respective owners.

## About this copy

This source tree builds the [Windows 1.0.40 launcher](https://github.com/Okxmir/YKW3-PC-Releases/releases/tag/v1.0.40) and the [native Linux x86-64 preview](https://github.com/Okxmir/YKW3-PC-Releases/releases/tag/v1.0.40-linux-preview.1). For both platforms use main or the **YKW3-PC-Source-1.0.40-Windows-Linux.zip** asset on the Linux preview. The original Windows tag and its historical source archives are unchanged.

## Linux x86-64

For a first installation, download [YKW3-Linux-Online-x86_64.zip](https://github.com/Okxmir/YKW3-PC-Releases/releases/download/v1.0.40-linux-preview.1/YKW3-Linux-Online-x86_64.zip) and extract the entire folder. Keep the online profile beside the AppImage. The separate AppImage asset is for automatic updates. See the [Linux guide](linux/README.md) for dependencies, source builds, signed updates and user data locations.

Ubuntu 24.04 CI verified launcher startup, native module compilation, sample HD processing and menu routing in five languages. The Linux and Windows network clients exchanged test traffic in both directions for all three activities. Full Linux gameplay with a cartridge and two-player sessions still need confirmation.

## Current features

Changes since the 1.0.36 source snapshot include multiplayer menu routing for dual screens, HD stripe and face recovery, and updated battle icons and menu lettering for the English, French, German, Italian and Spanish editions. The engine includes the artwork patches. Applying them requires matching HD textures.

The developer documentation, file layout and build instructions in this copy use English. The game retains its five European languages. Localized text, internal identifiers, test inputs, hashes and protocol values may use other languages.

The archive contains source code, build resources, test scripts and graphics tools. Supply your own game data, toolchain and external libraries. ROMs, generated game modules, player profiles, saved games, private signing keys, compiled executables and dependency binaries are excluded.

## Build on Windows x64

Extract the entire archive to a short path such as C:\Y3src. Open a Visual Studio x64 developer PowerShell with MSVC C++20, .NET Framework 4.8 and WPF, Windows SDK 10.0.26100.0, Windows PowerShell, PowerShell 7, Python 3, CMake 3.24 or newer, Ninja and vcpkg. The C# build uses Windows.winmd from the SDK UnionMetadata directory.

Run the following commands at the root of the extracted source tree. Adjust the vcpkg path to match your installation.

~~~powershell
$env:VCPKG_ROOT = 'C:\vcpkg'
& "$env:VCPKG_ROOT\vcpkg.exe" install sdl3 curl libarchive zstd libjpeg-turbo zlib libspng --triplet x64-windows
pwsh -NoProfile -File .\Build.ps1
~~~

The Windows build also uses linux/pack.cpp for the shared native HD encoder. Keep the linux directory when building on Windows. The build creates Engine.exe, Launcher.exe, Builder.exe, Builder\codec.dll and supporting files in build. It checks that the launcher embeds and selects the newly compiled engine. Pass -Jobs 4 to limit parallel compilation. Run Engine.ps1 to build just the engine.

To build the optional ctrx and recomp tools, install Rust with a Cargo version supporting the 2024 edition and run Tools.ps1. This optional step was not tested when this archive was prepared. Building the executables alone does not install the game.

## Configure your own services

This copy omits the original Supabase hostname, publishable key, shared matchmaking seed, Discord application ID and legacy registration key. It builds without them. The Supabase bridge stays off until configured.

1. For a separate multiplayer service, use your own Supabase Realtime project. In work/BlastersOnline/Project.cs set Host to your project hostname without a URL scheme and Key to its publishable key. Never put a server secret or service role key in the launcher.
2. In work/Release123/Compiled/Group.cs set Seed to a new Base64 value made from 32 random bytes. Use the same value for clients that should play together. This value is bundled in the client. Treat it as public, and enforce access rules on your server.
3. For Discord Rich Presence, set AppId in work/SingleROM/DiscordPresence.cs to your own public application ID.
4. Work in a separate build directory. The updater still references the public upstream distribution and its public verification key. Before distributing a fork, configure your own release destination and signing process. Never include a private key in source or build output.

## Source map

- work/Release140 contains the current input routing, GPU texture recovery, remaster integration and embedded HD atlas. Atlas.inc holds the compressed artwork, rectangles and sheet lookup table used by Atlas.h. No artwork generation step is needed. See [release notes](work/Release140/Notes.md).
- work/Release136 contains the shared launcher, engine components, shaders and historical release scripts. Fresh/Builder and Fresh/sdk contain the HD builder code and module interfaces.
- Production.cmake selects current C++ files on top of work/SingleROM/Host. BuildLauncher.ps1 under work/Release136 selects C# files, the launcher theme and the five languages of the Infinite Inferno patches. Earlier folder numbers identify the origin of shared components.
- work/sources/clockwork contains upstream code and Rust tools. Reconstruction contains the decoder, graphics preparation scripts and older development utilities.
- Start with Build.ps1. Historical test, packaging and publishing scripts may refer to other versions, local fixtures and example paths. Review them before use. The historical notes describe the versions they were written for.

MANIFEST.sha256 lists the digest of each file in this source package except itself, using the exact bytes stored in Git. Verify it before building or converting line endings. The original signed release inventory under work/Release140/Fresh describes the official binary distribution. It does not authenticate a custom build or the translated sources. Third-party notices are in work/Release136/Fresh/Licenses and the respective source directories.
