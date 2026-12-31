param([string]$Destination,[switch]$Preview)
$ErrorActionPreference='Stop'
$src=Split-Path $PSScriptRoot -Parent
$origin=Join-Path (Split-Path (Split-Path $src -Parent) -Parent) 'Reconstruction\config'
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$refs=@('WindowsBase','PresentationCore','PresentationFramework')|ForEach-Object {"/r:$net\WPF\$_.dll"}
$refs+=@("/r:$net\System.Xaml.dll","/r:System.IO.Compression.FileSystem.dll","/r:System.IO.Compression.dll","/r:System.Drawing.dll")
$refs+='/r:System.Web.Extensions.dll'
$files=@("$src\Kit.cs","$src\Setup.cs","$src\DiscordPresence.cs","$origin\Framework.cs")
$files+=@('Trust','Approved','Updater','Startup')|ForEach-Object {"$src\Updates\$_.cs"}
$files+=@('Filter','Focus','PadArt','Refine')|ForEach-Object {"$src\PadUpdate\$_.cs"}
$files+=@('Bindings','Window','Controls','Display')|ForEach-Object {"$PSScriptRoot\$_.cs"}
if(!$Destination){$Destination="$src\Kit"}
$Destination=$Destination.Replace('/','\')
$exe="$Destination\Builder.exe"
if($Preview){$files+="$PSScriptRoot\Preview.cs";$refs+='/main:YW3PC.Preview';$exe="$Destination\Preview.exe"}
& "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\Builder.ico" "/resource:$origin\Style.xaml,Style.xaml" "/out:$exe" @refs @files
if($LASTEXITCODE){throw "Compilation failed"}
if(!$Preview){foreach($name in 'Launcher.exe'){Copy-Item -LiteralPath $exe -Destination "$Destination\$name" -Force}}

