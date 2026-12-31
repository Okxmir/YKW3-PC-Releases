[CmdletBinding()]
param([string]$Controle)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$code = Join-Path $PSScriptRoot 'config'
$build = Join-Path $root 'work/build'
$exe = Join-Path $build 'Configurer.exe'
$dotnet = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319'
$csc = Join-Path $dotnet 'csc.exe'
$refs = @('WindowsBase','PresentationCore','PresentationFramework') | ForEach-Object { "/r:$dotnet\WPF\$_.dll" }
$refs += "/r:$dotnet\System.Xaml.dll"
$fichiers = @('titre.png','ville.jpg','amis.png','boxicon.png','cecicon.png','cecicon2.png','cecicon3.png') | ForEach-Object { "/resource:$build\illustrations\$_,$_" }
$fichiers += @("/resource:$build\icone.png,icone.png","/resource:$code\Style.xaml,Style.xaml")
if (Test-Path -LiteralPath "$code\Packs.txt") { $fichiers += "/resource:$code\Packs.txt,Packs.txt" }
$src = (Get-ChildItem -LiteralPath $code -File -Filter '*.cs').FullName
if (Test-Path -LiteralPath $exe) {
    $bak=Join-Path $root ("work\originaux\Configurer-"+[datetime]::Now.Ticks+".exe")
    Copy-Item -LiteralPath $exe -Destination $bak
}
& $csc /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$build\icone.ico" "/out:$exe" @refs @fichiers @src
if ($LASTEXITCODE -ne 0) {throw 'Compilation of the impossible panel.'}
if ($Controle) {
    if($Controle -notmatch '^[a-zA-Z0-9_-]+$') {throw 'Name of incorrect check.'}
    $base = if ($env:YKW3_ESSAIS) { (Resolve-Path -LiteralPath $env:YKW3_ESSAIS).Path } else { Join-Path $root 'work\essais' }
    $dest=Join-Path $base $Controle
    if (Test-Path -LiteralPath $dest) {throw 'Choose a new control profile.'}
    $opts=@('--controle',('"' + $dest + '"'),('"' + (Join-Path $root 'YoKaiWatch3') + '"'))
    $p=Start-Process -FilePath $exe -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
    if($p.ExitCode -ne 0) {Get-Content "$dest\erreur-*.txt" -First 12; throw 'Control of the failed panel.'}
    Get-Content -LiteralPath "$dest\controle.txt"
}
