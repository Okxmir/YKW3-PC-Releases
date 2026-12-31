param([Parameter(Mandatory=$true)][string]$Build)
$ErrorActionPreference='Stop'
$n="$(Split-Path $PSScriptRoot)\BlastersOnline"
$w=Split-Path $n
$src="$w\SingleROM"
$origin="$(Split-Path $w)\Reconstruction\config"
$dst="$w\Release123\Compiled"
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$refs=@('WindowsBase','PresentationCore','PresentationFramework')|ForEach-Object {"/r:$net\WPF\$_.dll"}
$refs+=@("/r:$net\System.Xaml.dll","/r:System.IO.Compression.FileSystem.dll","/r:System.IO.Compression.dll","/r:System.Drawing.dll","/r:System.Web.Extensions.dll","/r:System.Runtime.dll","/r:System.Runtime.WindowsRuntime.dll","/r:C:\Program Files (x86)\Windows Kits\10\UnionMetadata\10.0.26100.0\Windows.winmd")
$files=@("$PSScriptRoot\Kit.cs","$PSScriptRoot\Setup.cs","$src\DiscordPresence.cs","$origin\Framework.cs","$w\Dungeons\InfiniteInferno\Inferno.cs","$dst\Catalog.cs")
$files+=@('Trust','Approved','Updater','Startup')|ForEach-Object {"$src\Updates\$_.cs"}
$files+=@('Filter','Focus','PadArt','Refine')|ForEach-Object {"$src\PadUpdate\$_.cs"}
$files+=@('Bindings','Controls','Display')|ForEach-Object {"$src\FastBuilder\$_.cs"}
$files+=@('Project','Realtime')|ForEach-Object {"$n\$_.cs"}
$files+=@("$dst\Group.cs","$dst\Match.cs")
$files+="$PSScriptRoot\Window.cs"
$files+="$PSScriptRoot\Storage.cs"
$refs+="/resource:$PSScriptRoot\catalog.json,PC.Storage"
$refs+="/resource:$Build\Engine.exe,PC.Game"

if(!(Test-Path "$Build\Engine.exe")){throw 'Missing runtime'}
foreach($id in 'Style.xaml','MenuTextureHints','Inferno.common.gz','Inferno.en.gz','Inferno.fr.gz','Inferno.de.gz','Inferno.it.gz','Inferno.es.gz'){
 if(!(Test-Path -LiteralPath "$dst\$id")){throw "Missing resource $id"}
 $refs+="/resource:$dst\$id,$id"
}
& "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\Builder.ico" "/out:$Build\Launcher.exe" @refs @files
if($LASTEXITCODE){throw 'Compilation failed'}
Get-Item "$Build\Launcher.exe"|Select-Object FullName,Length





Copy-Item "$Build\Launcher.exe" "$Build\Builder.exe" -Force
