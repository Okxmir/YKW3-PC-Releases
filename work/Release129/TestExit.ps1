param($Target=$PSScriptRoot)
$ErrorActionPreference='Stop'
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Target\Launcher.exe"))
$t=$asm.GetType('Kit')
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$start=[Diagnostics.ProcessStartInfo]::new()
$start.UseShellExecute=$false
$start.EnvironmentVariables['YKW3_PACKS']='example'
$start.EnvironmentVariables.Remove('YKW3_SERIAL_TEXTURES')
$t.GetMethod('StartOptions',$flags).Invoke($null,@($start,$false))
if($start.EnvironmentVariables['YKW3_SAFE_START'] -or $start.EnvironmentVariables['YKW3_SERIAL_TEXTURES']){throw 'default'}
$t.GetMethod('StartOptions',$flags).Invoke($null,@($start,$true))
if($start.EnvironmentVariables['YKW3_SAFE_START'] -ne '1' -or $start.EnvironmentVariables['YKW3_SERIAL_TEXTURES'] -ne '1' -or $start.EnvironmentVariables['YKW3_PACKS'] -ne 'example'){throw 'recovery'}
foreach($code in @(0,-805306369,-1073741819,2)){
 $result='clean'
 try{$t.GetMethod('CheckGameExit',$flags).Invoke($null,@([int]$code))}catch{$result=$_.Exception.GetBaseException().GetType().Name}
 "$code $result"
 if($result -ne $(if($code -eq 0){'clean'}elseif($code -eq -805306369){'GameStopped'}else{'IOException'})){throw 'exit mapping'}
}
