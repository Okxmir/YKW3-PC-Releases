# Publish a PC Builder Update

The public repository [Okxmir/YKW3-PC-Releases](https://github.com/Okxmir/YKW3-PC-Releases) is used only for published versions. Upon delivery of the system, it is empty. Version 1.0.0 is ready on D in folder `YoKaiWatch3-1080p\Releases\v1.0.0`.

## For players

1. Close the game, Builder and Launcher. For an old portable installation, extract `YKW3-PC-Builder.zip` in the folder that already contains `Engine.exe`. Accept the replacement of tool files and keep Data, Runtime and Asset folders. Do not delete the old folder.
2. Open `Launcher.exe`. The version appears in the title. If the ROM is missing at the registered location, return the ROM to its place or select it in the Builder.
3. On subsequent launches, the Launcher and Builder check the latest public release. They re-launch the same program after installation. A player in full game does not receive anything until his next opening.

Private edition that starts with Configurer.exe and YoKaiWatch3.exe is distinct. Do not extract the portable kit over this edition.

## First publication

Open PowerShell in the working folder on the signature PC. The following command creates the online draft. It also initializes the main branch by an empty commit if the repository is empty. It does not push any work files into the branch.

```powershell
Set-Location 'C:\Y3src\work\SingleROM\Updates'
.\Make-Release.ps1 -Version 1.0.0 -Draft
```

Open [GitHub releases](https://github.com/Okxmir/YKW3-PC-Releases/releases), check the five attachments, add version notes, choose **Set as the latest release**, then **Publishing release**. Keep the exact names and tag `v1.0.0`. Leave unchecked the preversion box. To share with players, give the link of [Full IPZ](https://github.com/Okxmir/YKW3-PC-Releases/releases/latest/download/YKW3-PC-Builder.zip) Once the first version is released.

## Next patch

In the private project, integrate and test patches in the Kit folder. For engine correction, use the compiled portable version `obj\clockwork.exe` under the name `Kit\Engine.exe`. Never copy the game's private executable. If only the Launcher commands have changed, add `-RebuildLauncher` at the preparation command. Allowable files are listed in Files.txt and Approved.cs.

```powershell
.\Make-Release.ps1 -Version 1.0.1
```

This command prepares and checks the five files locally. Test the new ZIP on a copy of the installation before creating the draft.

```powershell
.\Make-Release.ps1 -Version 1.0.1 -Draft
```

Publish the draft as described above. Each version has an increasing number and its own folder. To cancel a regression, republish files that were working with a higher number. An old version never replaces a newer one. If a draft already exists, open it in GitHub.

## What each version contains

| File | Role |
|---|---|
| Update.txt | Signed list of SHA-256 files and fingerprints requested at each normal boot |
| Launcher.zip | Launcher.exe and Builder.exe |
| Engine.zip | Portable engine |
| Tools.zip | Processing Scripts, Libraries, SDK, Tools, Licenses and Help |
| YKW3-PC-Builder.zip | Full installation of kit for new players or first migration |

The program recovers the [attachments of the latest version](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) then the checked tag. Each modified group is downloaded in full, but only its different files are replaced. The scripts distributed in the archive are readable by the public. Private project sources, ROMs, generated modules, profiles and HD textures are not part of the versions.

Standard updates keep existing packages. A change in texture manufacturing process does not retroactively alter the textures already manufactured. Provide for a targeted migration for this, for an incompatible modification of the game module or for a change to the list of allowed files.

## In case of a problem

- No connection or version available. The program uses the installed files. To disable verification, create an empty file `Data\Offline.txt`. Remove this file to reactivate it.
- In case of failure, consult `Data\Updates.log`. Close other programs that use binary and restart. Keep folder `.Updates` until the end of recovery.
- The signature uses the RSA key of the Windows account that has prepared the initial version, in the user container `YKW3-PC-Releases-v1`. Keep this profile and provide a secure key backup before any relocation. The private key must never be sent to GitHub. Without it, the old Launchers will no longer be able to check new versions, and manual migration will be required.
- The creation of drafts uses [GitHub CLI](https://cli.github.com/manual/gh_release_create) with the authorized deposit account. Players do not need any GitHub account.
