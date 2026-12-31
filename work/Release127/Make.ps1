$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$cs=Get-Content ../Release123/Setup.cs -Raw
$first=$cs.IndexOf('        double free=0;')
$end=$cs.IndexOf('        settings.IsEnabled=run.IsEnabled=lang>=0;',$first)
if($first -lt 0 -or $end -lt $first){throw 'Storage block'}
$cs=$cs.Substring(0,$first)+(Get-Content Storage.cs.inc -Raw)+[Environment]::NewLine+$cs.Substring($end)
$cs=$cs.Replace('edition,space,nativeLine','edition,space,workspaceHint,nativeLine').Replace('space=Libelle("",14,Texte);Dans(racine,space,x,331,w,26);','space=Libelle("",14,Encre,true);Dans(racine,space,x,329,w,22);'+[Environment]::NewLine+'        workspaceHint=Libelle("",13,Texte);Dans(racine,workspaceHint,x,350,w,22);')
$cs|Set-Content Setup.cs -Encoding utf8BOM
if((Get-FileHash ../Release126/Kit/Engine.exe).Hash -ne '5A68D27C52E4AB8DC68130793044B0866D0AD8B00B82EC02518FA2E736CED0EF'){throw 'Engine'}
Copy-Item ../Release126/Kit/Engine.exe .
(Get-Content ../Release126/Launcher.ps1 -Raw).Replace('$w\Release123\Setup.cs','$PSScriptRoot\Setup.cs')|Set-Content Launcher.ps1 -Encoding utf8BOM
& ./Launcher.ps1
