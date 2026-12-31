$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$target="$PSScriptRoot\TrialCheck"
$bin=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$PSScriptRoot\Launcher-Opti-Local.exe"))
$flags=[Reflection.BindingFlags]'Static,NonPublic,Public'
$bin.GetType('Kit').GetField('root',$flags).SetValue($null,$target)
foreach($n in 1,2){
 $chosen=$bin.GetType('Match').GetMethod('Runtime',$flags).Invoke($null,@())
 if($chosen -eq "$target\Engine.exe" -or (Get-FileHash $chosen).Hash -ne (Get-FileHash "$PSScriptRoot\Engine.exe").Hash){throw 'Runtime mismatch'}
 "Local app selects $chosen"
}
if((Get-FileHash "$target\Engine.exe").Hash -ne (Get-FileHash "$PSScriptRoot\..\Release133\Fresh\Engine.exe").Hash){throw 'base changed'}
