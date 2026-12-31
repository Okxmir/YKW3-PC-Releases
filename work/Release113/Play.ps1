param($name,$scenario,$role,[switch]$previous,[switch]$hd,[switch]$button,[switch]$prod,[switch]$camp,[int]$theme=0,[switch]$local)
$ErrorActionPreference='Stop'
$h=$PSScriptRoot;$w=Split-Path $h;$n="$w/BlastersOnline";$r="$w/Release112"
$copy=(New-Item -ItemType Directory -Path "$h/QA/$name/$role/Game").FullName
$test=Split-Path $copy
$base="$n/QA/Ready3/Game"
$path=if($previous){"$r/Published/YKW3-PC-Builder.zip"}else{"D:/YoKaiWatch3-1080p/Releases/v1.0.13/YKW3-PC-Builder.zip"}
Expand-Archive -LiteralPath $path -DestinationPath $copy
if($hd){New-Item -ItemType Junction -Path "$copy/Assets" -Target (Get-Item "$base/Assets").Target|Out-Null}
New-Item -ItemType Junction -Path "$copy/Runtime" -Target (Get-Item "$base/Runtime").Target|Out-Null
Copy-Item "$base/Data" -Destination "$copy/Data" -Recurse
$old=if($role -eq 'Host'){"$w/Pad110/NetApps5"}else{"$w/Pad110/NetApps6"}
if($camp){$old="$n/Host4"}
$profile=(New-Item -ItemType Directory -Path "$test/Profile").FullName
Get-ChildItem "$old/profile" | Where-Object { !$_.LinkType -and $_.Name -notlike '*.lock' } |Copy-Item -Destination $profile -Recurse
New-Item -ItemType Junction -Path "$profile/modules" -Target (Get-Item "$old/profile/modules").Target|Out-Null
(Get-Content "$profile/settings.ini") -replace '^frame_interpolation=.*','frame_interpolation=1'|Set-Content "$profile/settings.ini" -Encoding ASCII
if(!$hd){
 $last=Get-Content "$copy/Data/LastGame.txt" -First 1
 [IO.File]::WriteAllLines("$copy/Data/LastGame.txt",@($last,'2'))
 foreach($p in "$copy/Data/settings.ini","$profile/settings.ini"){(Get-Content $p) -replace '^hd_textures=.*','hd_textures=0' -replace '^hd_movies=.*','hd_movies=0'|Set-Content $p -Encoding ASCII}
}
$env:YW2_CONTROL=$test
if($prod){
 Copy-Item "$profile/console_id" "$copy/Data/console_id" -Force
 Get-ChildItem "$profile/games" |Copy-Item -Destination "$copy/Data/games" -Recurse -Force
 (Get-Content "$copy/Data/settings.ini") -replace '^fullscreen=.*','fullscreen=0' | Set-Content "$copy/Data/settings.ini" -Encoding ASCII
 [Environment]::SetEnvironmentVariable("YKW3_TEST_DATA",[NullString]::Value)
}else{$env:YKW3_TEST_DATA=$profile}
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
if($local){
 $cmd=$cmd[0..$end]+@('hold a 12','wait 165','shot network')
}
if($theme){
 $change=@('click 245 137 12','wait 105','hold a 12','wait 178')+(@('hold right 12','wait 62')*$theme)+@('shot theme','hold a 12','wait 120','hold a 12','wait 150','hold b 12','wait 153','shot pad')
 $cmd=$cmd[0..14]+$change+$cmd[15..($cmd.Length-1)]
 if($scenario -eq 'Med1'){
    $idx=[array]::IndexOf($cmd,'shot p3')
    $cmd=$cmd[0..$idx]+@('hold up 12','wait 65','hold a 12','wait 163')+$cmd[($idx+3)..($cmd.Length-1)]
 }
}
if($camp){
 $cmd=(Get-Content "$n/Host4/cmd" -First 16)+@('hold x 12','wait 151','shot pad1','hold r 12','wait 115','shot pad2','hold r 12','wait 104','shot pad3')
}
$cmd|Set-Content "$test/cmd" -Encoding ASCII
Start-Process -FilePath "$n/QA/FullPlay.exe" -WorkingDirectory $copy -WindowStyle Hidden -PassThru
