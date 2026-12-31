param([string]$exe="$PSScriptRoot\Engine.exe")
$ErrorActionPreference='Stop'
function Invoke-BattleReplay([string]$label,[string]$steps){
  $name=$label+"-"+(Get-Date -Format yyyyMMddHHmmssff)
  $result=& "$PSScriptRoot\probe.ps1" -name $name -exe $exe -steps $steps
  if($result -notmatch 'Test PID (\d+)'){throw 'Test window unavailable'}
  $process=Get-Process -Id ([int]$Matches[1])
  if(!$process.WaitForExit(320000)){throw "Timeout in $name"}
  if($process.ExitCode -ne 0){throw "Error in $name"}
  return "$PSScriptRoot\$name"
}
$nav=Invoke-BattleReplay 'Pad' 'shot hud;axis lefty 32000 8;wait 22;shot soul;axis lefty 32000 8;wait 28;shot target;axis lefty 32000 8;wait 28;shot purify;axis lefty 32000 8;wait 28;shot items;axis lefty 32000 8;wait 28;shot gun;axis lefty 32000 8;wait 28;shot wrap;axis lefty -32000 8;wait 28;shot up;hold a 10;wait 490;shot activation;drag 282 163 325 80 46;wait 90;shot medal;wait 180;shot next;hold a 12;wait 80;shot next2;quit'
$rows=@{soul=35;target=23;purify=147;items=159;gun=91;wrap=35;up=91}
foreach($shot in $rows.Keys){
  $cursor=Import-Csv "$nav\$shot.tsv" -Delimiter "`t"|Where-Object {$_.screen -eq '1' -and $_.hash -eq '4e9327c68a97824b' -and $_.vertices -eq '6' -and [float]$_.y0 -eq $rows[$shot] -and [math]::Abs([float]$_.x1-[float]$_.x0-34) -lt 1}
  if(!$cursor){throw "Unexpected hand at $shot in $nav"}
}
if((Get-Content "$nav\activation.zones" -First 1) -ne 'blasters_menu'){throw 'A did not open the Blaster'}
$shotPath=Invoke-BattleReplay 'Mouse' 'shot combat109;pixel 277 259 10;wait 795;shot medals;drag 282 163 325 80 46;wait 64;shot load;wait 180;shot wheel;drag 325 163 325 81 45;wait 194;shot enemy;wait 235;shot aim;hold a 12;wait 14;shot bullet;wait 39;shot impact;hold a 12;wait 34;shot bullet2;hold a 12;wait 165;shot confirm;quit'
foreach($shot in 'medals','load','aim'){
  if((Get-Content "$shotPath\$shot.zones" -First 1) -ne 'blasters_menu'){throw "Unexpected UI at $shot"}
}
"Inspect visual feedback in $nav and $shotPath"
