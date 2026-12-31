$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$match=Get-Content ../Release123/Compiled/Match.cs -Raw -Encoding utf8
# Use a private, content-addressed runtime beside the existing install.
$match=$match.Replace('string path=Path.Combine(Kit.root,"Engine.exe");','string path=Path.Combine(Kit.root,"Engine-Opti-Local.exe");')
$match|Set-Content LocalMatch.cs -Encoding utf8NoBOM
$kit=Get-Content ../Release133/Kit.cs -Raw -Encoding utf8
$kit=$kit.Replace('Startup.Check(args,out version)','Startup.Check(new[]{"--local-trial"},out version)').Replace('form.Title+=version;', 'form.Title+="   ·   Local performance test (1.0.33)";')
$kit|Set-Content LocalKit.cs -Encoding utf8NoBOM
$build=Get-Content ../Release133/Launcher.ps1 -Raw
$build.Replace('$dst\Match.cs','$PSScriptRoot\LocalMatch.cs').Replace('$PSScriptRoot\Kit.cs','$PSScriptRoot\LocalKit.cs').Replace('$PSScriptRoot\Launcher.exe','$PSScriptRoot\Launcher-Opti-Local.exe')|Set-Content MakeTrial.ps1
./MakeTrial.ps1
if(!(Test-Path TrialCheck)){New-Item TrialCheck -ItemType Directory|Out-Null;Copy-Item ../Release133/Fresh/Engine.exe,../Release133/Fresh/Update.txt TrialCheck}
powershell.exe -NoProfile -File ./CheckTrial.ps1
if($LASTEXITCODE){throw 'launcher verification failed'}
