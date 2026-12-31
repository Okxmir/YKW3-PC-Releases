param($dest,$scriptname)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$scenario=(Get-Content ../essais/menuKitFr/cmd -First 9)+@('wait 405','shot pre','wait 46','hold a 12','until exploration 1050','shot start')+(Get-Content $scriptname)
$scenario|Set-Content "$dest/cmd" -Encoding ascii
$p=Start-Process -FilePath "$PWD\$dest\Launcher.exe" -WorkingDirectory "$PWD\$dest" -ArgumentList '--check' -WindowStyle Hidden -PassThru
if(!$p.WaitForExit(240000)){Add-Content "$dest/cmd" 'quit';throw 'timeout'}
Get-Content "$dest/Dernier-test.log" |Select-String '^banque:|interface:|fatal' |Select-Object -Last 21

