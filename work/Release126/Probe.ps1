$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here
$env:Path="$w\Release125\Kit;$env:Path"
$cmd=Get-Content Build.cmd
@($cmd[0..2];($cmd|Where-Object {$_ -like '* -c *Replay.cpp'}).Replace('Replay','Probe').Replace('/O2 /Ob2','/Od');$cmd[2];($cmd|Where-Object {$_ -like 'link.exe *Replay.exe*'}).Replace('Replay','Probe');'exit /b %errorlevel%')|Set-Content Probe.cmd -Encoding ASCII
Push-Location "$w\SingleROM\obj";try{& "$here\Probe.cmd";if($LASTEXITCODE){throw 'build'}}finally{Pop-Location}
& ./Probe.exe
if($LASTEXITCODE){throw 'probe'}
