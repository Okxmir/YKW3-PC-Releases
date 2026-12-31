param(
 [Parameter(Mandatory=$true)][string]$Path,
 [Parameter(Mandatory=$true)][string]$Name,
 [Parameter(Mandatory=$true)][string]$ScriptFile
)
# Exercise the exact method bound to Play on an independent, offline
# staging *clone*, including its own real Data folder and launcher lock.
$ErrorActionPreference='Stop'
. "$PSScriptRoot\profiles.ps1"
$dir=(Resolve-Path -LiteralPath $Path).Path
$safe=(Resolve-Path -LiteralPath "$VerifyRoot\Dungeons\Limbes-lab").Path.TrimEnd('\')+'\'
if(!$dir.StartsWith($safe,[StringComparison]::OrdinalIgnoreCase) -or !(Test-Path -LiteralPath "$dir\Data\Offline.txt")){throw 'Use an isolated offline staging profile'}
$store="$dir\Data"
$test="$PSScriptRoot\Trials\$Name"
if($Name -notmatch '^[a-zA-Z0-9_-]+$' -or (Test-Path -LiteralPath $test)){throw 'Use an unused test name'}
[void][IO.Directory]::CreateDirectory($test)
Copy-Item -LiteralPath $ScriptFile -Destination "$test\cmd"
$env:YKW3_TEST_DATA=$store
$env:YW2_CONTROL=$test
$assembly=[Reflection.Assembly]::LoadFile("$dir\Launcher.exe")
$kit=$assembly.GetType("Kit",$true)
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$kit.GetField("root",$flags).SetValue($null,$dir)
$kit.GetField("store",$flags).SetValue($null,$store)
$method=$kit.GetMethod("Prepare",$flags)
[Environment]::CurrentDirectory=$dir
$lock=[IO.File]::Open("$store\Setup.lock",'OpenOrCreate','ReadWrite','None')
try {
 $profile=[Activator]::CreateInstance($assembly.GetType("YW3PC.Profil",$true))
 if($profile.Selection -lt 0){throw 'Installed game not detected'}
 Write-Output ("Playing {0} in mode {1}" -f $profile.Selection,$profile.Mode)
 $result=$method.Invoke($null,[object[]]@($profile.Cartouche,[int]$profile.Selection,[int]$profile.Mode,$true))
 if($result -ne $profile.Selection){throw 'Wrong edition'}
 if(!(Test-Path -LiteralPath "$test\hall.png")){throw 'Did not reach the end of the input script'}
}finally{$lock.Dispose()}