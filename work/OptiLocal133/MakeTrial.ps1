$ErrorActionPreference='Stop'
$n="$(Split-Path $PSScriptRoot)\BlastersOnline"
$w=Split-Path $n
$src="$w\SingleROM"
$origin="$(Split-Path $w)\Reconstruction\config"
$dst="$w\Release123\Compiled"
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$refs=@('WindowsBase','PresentationCore','PresentationFramework')|ForEach-Object {"/r:$net\WPF\$_.dll"}
$refs+=@("/r:$net\System.Xaml.dll","/r:System.IO.Compression.FileSystem.dll","/r:System.IO.Compression.dll","/r:System.Drawing.dll","/r:System.Web.Extensions.dll","/r:System.Runtime.dll","/r:System.Runtime.WindowsRuntime.dll","/r:C:\Program Files (x86)\Windows Kits\10\UnionMetadata\10.0.26100.0\Windows.winmd")
$files=@("$PSScriptRoot\LocalKit.cs","$PSScriptRoot\Setup.cs","$src\DiscordPresence.cs","$origin\Framework.cs","$w\Dungeons\InfiniteInferno\Inferno.cs","$dst\Catalog.cs")
$files+=@('Trust','Approved','Updater','Startup')|ForEach-Object {"$src\Updates\$_.cs"}
$files+=@('Filter','Focus','PadArt','Refine')|ForEach-Object {"$src\PadUpdate\$_.cs"}
$files+=@('Bindings','Controls','Display')|ForEach-Object {"$src\FastBuilder\$_.cs"}
$files+=@('Project','Realtime')|ForEach-Object {"$n\$_.cs"}
$files+=@("$dst\Group.cs","$PSScriptRoot\LocalMatch.cs")
$files+="$PSScriptRoot\Window.cs"
$files+="$PSScriptRoot\Storage.cs"
$refs+="/resource:$PSScriptRoot\catalog.json,PC.Storage"
$refs+="/resource:$PSScriptRoot\Engine.exe,PC.Game"

if(!(Test-Path "$PSScriptRoot\Engine.exe")){throw 'Missing runtime'}
if((Get-FileHash "$dst\Launcher.exe").Hash -ne (Get-FileHash "$w\Release124\Kit\Launcher.exe").Hash){throw 'Missing reference'}
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$dst\Launcher.exe"))
foreach($id in $asm.GetManifestResourceNames()){
 if($id -eq 'PC.Game'){continue}
 $source=$asm.GetManifestResourceStream($id)
 try{if((Get-FileHash -InputStream $source).Hash -ne (Get-FileHash -LiteralPath "$dst\$id").Hash){throw $id}}finally{$source.Dispose()}
 $refs+="/resource:$dst\$id,$id"
}
& "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\Builder.ico" "/out:$PSScriptRoot\Launcher-Opti-Local.exe" @refs @files
if($LASTEXITCODE){throw 'Compilation failed'}
Get-Item "$PSScriptRoot\Launcher-Opti-Local.exe"|Select-Object FullName,Length






