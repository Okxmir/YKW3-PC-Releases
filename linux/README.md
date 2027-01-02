# Native Linux x86-64 preview

Based on the public Windows 1.0.40 sources. This preview targets Ubuntu 24.04 x86-64 on X11 or XWayland. The integrated .NET launcher runs on the Linux runtime. The SDL3 engine, Rust tools, decoder and game module are Linux ELF files. No Wine, Proton, Windows binaries or Windows SDK are used to play.

Network testing used isolated sessions on the same service as Windows. Full gameplay and hardware performance on Linux remain unverified. Local and Online use public Supabase Realtime channels. Participants can see player names and receive game traffic. Play with trusted partners.

## Running

Download [YKW3-Linux-Online-x86_64.zip](https://github.com/Okxmir/YKW3-PC-Releases/releases/download/v1.0.40-linux-preview.1/YKW3-Linux-Online-x86_64.zip) and extract all files into a writable folder. You need a Vulkan driver, a working desktop and a native C compiler with development headers. On Ubuntu install `build-essential`. Then run

```sh
chmod +x YKW3-Linux-Builder-x86_64.AppImage
./YKW3-Linux-Builder-x86_64.AppImage
```

If FUSE is unavailable use `./YKW3-Linux-Builder-x86_64.AppImage --appimage-extract-and-run`. Keep the AppImage in a user-writable directory.

Choose your own supported 4 GiB European .3ds dump. The launcher checks the header and SHA-256, builds the language-specific module, and prepares the matching expansion. English, French, German, Italian and Spanish have separate modules. Play builds the module if necessary. Hold Ctrl when clicking Play to request recovery settings.

Settings, artwork, generated modules, saves and logs live under `$XDG_DATA_HOME/ykw3/Data` or `~/.local/share/ykw3/Data`. The update package does not contain game data or saves. The launcher takes a lock while an instance is running. Local saves are independent from Windows.

## Optional HD

Use Files to open the packs directory. You can reuse your own matching Common and Languages directories under `~/.local/share/ykw3/Assets`. Alternatively set YKW3_PACKS to an absolute path for playback only. Do not copy Windows game modules.

Building textures locally requires Python 3.12+ with venv and free disk space. Movies also need FFmpeg with Mobiclip support. On Ubuntu install `python3-venv ffmpeg`. Build HD creates an isolated environment on demand and installs CPU PyTorch, NumPy, Pillow and Zstandard. It downloads the verified model archive and reads only the model weights. Set YKW3_PYTHON to the absolute path of a compatible Python environment to use an existing PyTorch runtime instead. No Windows GPU provider is loaded. Linux JPEG output may differ from the Windows encoder. Check Data/Build.log for failed builds.

## Build from source

Use Ubuntu 24.04, Python 3.12, Rust with Cargo supporting edition 2024, .NET SDK 10 and Git. From the repository root run

```sh
bash linux/deps.sh
bash linux/build.sh
```

The dependency script installs development packages with apt and builds the pinned SDL3 revision under ~/.local/sdl3. The build downloads hash-checked packaging tools. Find the AppImage and the test screenshots in out/. CI requires no dump or signing credentials.

## Service configuration

Keep YKW3-Online.json next to the AppImage when extracting the configured preview. The launcher reads the file from the application directory, including after an automatic update. Game shows Configured when the profile is valid. That label does not guarantee server connectivity. Use Local or Online in Blasters T, casual battles and medal trades. Ranked play is separate. Use the same builds and service as your Windows partners.

The source snapshot contains no live configuration. Distributors can supply a JSON object with Host (Supabase project hostname), Key (publishable client key) and Seed (the same base64 group value as the Windows client). The group is shared client data, never an authorization boundary. Never ship service-role or administrative credentials. Missing or invalid profiles leave offline play available. Do not commit the profile. The profile is external to the signed application and must come from the trusted distributor.

## Signed updates

Automatic updates are enabled by default. Files lets you check manually or disable the startup check. The launcher checks the latest stable GitHub release for Linux-x86_64.txt. When publishing a newer stable release, upload the AppImage to its matching version tag before uploading the signed Linux index. Carry the last Linux index forward if a release updates only Windows. An absent Linux manifest leaves this build usable. A Windows Update.txt is never used. The file is the Base64 RSA PKCS#1 v1.5 SHA-256 signature on its own line, then the exact ASCII body `YKW3-LINUX-X64-1 VERSION BYTES SHA256` followed by LF. The lowercase digest and size cover the complete YKW3-Linux-Builder-x86_64.AppImage attached to tag vVERSION. Increase the project version on release. Use the existing offline signing process with the public key in Trust.cs. Never send the signing key to CI.

The updater accepts only a newer signed version, verifies its size, digest and native ELF header and atomically replaces the AppImage in its directory and restarts the launcher. Data stays in user storage. No automatic public publishing is enabled here.
