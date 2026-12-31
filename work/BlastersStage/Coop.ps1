param($role,$name='Coop')
$ErrorActionPreference='Stop'
$u=$PSScriptRoot;$w=Split-Path $u;$k="$w/Release114"
$lab=(New-Item -ItemType Directory -Path "$u/$name/$role").FullName
$dir=(New-Item -ItemType Directory -Path "$lab/Game").FullName
$old="D:/YoKaiWatch3-1080p/Verifications/Online114/Camp1/$role/Game"
Get-ChildItem "$u/Kit"|Copy-Item -Destination $dir -Recurse
$data=(New-Item -ItemType Directory -Path "$dir/Data").FullName
Get-ChildItem "$old/Data"|Where-Object {$_.Name -notin 'Logs','Backups','Build.log' -and $_.Extension -ne '.lock'}|Copy-Item -Destination $data -Recurse
New-Item -ItemType Junction -Path "$dir/Runtime" -Target (Get-Item "$old/Runtime").Target|Out-Null
$env:YW2_CONTROL=$lab
$env:QA_EDITION=if($role -eq 'Host'){'1'}else{'0'}
$end=if($role -eq 'Host'){31}else{25}
Get-Content "$k/QA/Camp1/$role/cmd" -First $end|Set-Content "$lab/cmd" -Encoding ASCII
Start-Process -FilePath "$k/FullPlay.exe" -WorkingDirectory $dir -WindowStyle Hidden -PassThru
