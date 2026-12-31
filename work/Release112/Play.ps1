param($name,$scenario,$role,[switch]$previous,[switch]$button)
$ErrorActionPreference='Stop'
$h=$PSScriptRoot;$w=Split-Path $h;$n="$w/BlastersOnline";$r="$w/Release111"
$copy=(New-Item -ItemType Directory -Path "$h/QA/$name/$role/Game").FullName
$test=Split-Path $copy
$base="$n/QA/Ready3/Game"
$path=if($previous){"$r/Published/YKW3-PC-Builder.zip"}else{"D:/YoKaiWatch3-1080p/Releases/v1.0.12/YKW3-PC-Builder.zip"}
Expand-Archive -LiteralPath $path -DestinationPath $copy
New-Item -ItemType Junction -Path "$copy/Assets" -Target (Get-Item "$base/Assets").Target|Out-Null
New-Item -ItemType Junction -Path "$copy/Runtime" -Target (Get-Item "$base/Runtime").Target|Out-Null
Copy-Item "$base/Data" -Destination "$copy/Data" -Recurse
$old=if($role -eq 'Host'){"$w/Pad110/NetApps5"}else{"$w/Pad110/NetApps6"}
$profile=(New-Item -ItemType Directory -Path "$test/Profile").FullName
Get-ChildItem "$old/profile" | Where-Object { !$_.LinkType -and $_.Name -notlike '*.lock' } |Copy-Item -Destination $profile -Recurse
New-Item -ItemType Junction -Path "$profile/modules" -Target (Get-Item "$old/profile/modules").Target|Out-Null
(Get-Content "$profile/settings.ini") -replace '^frame_interpolation=.*','frame_interpolation=1'|Set-Content "$profile/settings.ini" -Encoding ASCII
$env:YW2_CONTROL=$test
$env:YKW3_TEST_DATA=$profile
$env:Path="$copy;$env:Path"
$cmd=Get-Content "$n/QA/$scenario/$role/cmd"
$end=[array]::IndexOf($cmd,$(if($scenario -eq 'Med1'){'shot trade'}else{'shot battle2'}))
if($end -lt 0){throw 'bad commands'}
if($button){
 $cmd=$cmd[0..$end]+@('hold down 12','wait 52','shot second','click 398 190 12','wait 165','shot question')
}else{
 $idx=[array]::IndexOf($cmd,'shot network')
 $cmd=$cmd[0..$idx]
}
$cmd|Set-Content "$test/cmd" -Encoding ASCII
Start-Process -FilePath "$n/QA/FullPlay.exe" -WorkingDirectory $copy -WindowStyle Hidden -PassThru
