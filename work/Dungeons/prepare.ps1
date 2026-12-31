param([Parameter(Mandatory=$true)][string]$Name)
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path $PSScriptRoot)
$base='D:\YoKaiWatch3-1080p\Verifications'
$src="$base\YKW3-1.0.4"
$game="$base\Dungeons\$Name"
if($Name -notmatch '^[A-Za-z0-9-]+$' -or (Test-Path -LiteralPath $game)){throw 'Choose an unused build name'}
$rom2=Get-Item -LiteralPath "C:\ExampleUser\Desktop\yokai watch 2 Toghetere\Yo-Kai Watch 2 - Psychic Specters (Europe) (En,Fr,De,Es,It,Nl,Ru).3ds"
$rom3=Get-Item -LiteralPath "$root\Yo-Kai Watch 3 (France).3ds"
$romfs="$game\Data\mods\00040000001d6900\romfs"
$py="$root\work\outils\ia\Scripts\python.exe"
$inputs=@("$($rom2.DirectoryName)\tools",$rom2.FullName,$rom3.FullName,$romfs)
& $py "$PSScriptRoot\import_zone.py" @inputs
if($LASTEXITCODE){throw 'Import failed'}
& $py "$PSScriptRoot\verify.py" @inputs
if($LASTEXITCODE){throw 'Verification failed'}
$bin="$root\work\SingleROM\obj"
Copy-Item -LiteralPath "$bin\clockwork.exe" -Destination "$game\Engine.exe"
Get-ChildItem "$bin\*.dll" | Copy-Item -Destination $game
foreach($p in 'msvcp140.dll','vcruntime140.dll','vcruntime140_1.dll'){Copy-Item -LiteralPath "$src\$p" -Destination $game}
foreach($p in 'modules','games','extdata','console_id','settings.ini','Cartridge.txt'){Copy-Item -LiteralPath "$src\Data\$p" -Destination "$game\Data" -Recurse}
New-Item -ItemType Junction -Path "$game\Assets" -Target "$src\Assets" |Out-Null
@('@echo off','cd /d "%~dp0"','set "YKW3_PACKS=%~dp0Assets"',('Engine.exe --play "'+$rom3.FullName+'"'))|Set-Content -LiteralPath "$game\Play.cmd" -Encoding ASCII
Write-Output "$game\Play.cmd"


