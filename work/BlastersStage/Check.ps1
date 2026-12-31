param($name)
$ErrorActionPreference='Stop'
$lab=Join-Path $PSScriptRoot $name
$zones=Get-Content "$lab/live.zones"
if($zones[0] -ne 'blasters_raid'){throw 'Not a dungeon'}
$areas=@{}
foreach($z in $zones[1..($zones.Length-1)]){
 $role,$sx,$sy,$sw,$sh,$x,$y,$w,$h,$mask=$z.Split(' ')
 if($areas.ContainsKey($role)){throw "Duplicate zone $role"}
 $x=[double]$x;$y=[double]$y;$w=[double]$w;$h=[double]$h
 if($x -lt 0 -or $y -lt 0 -or $x+$w -gt 428 -or $y+$h -gt 240 -or $w -le 0 -or $h -le 0){throw "Outside $role"}
 foreach($other in $areas.Keys){
  $r=$areas[$other]
  if($x -lt $r.right -and $y -lt $r.bottom -and $x+$w -gt $r.left -and $y+$h -gt $r.top){throw "Overlap $role and $other"}
 }
 $areas[$role]=@{left=$x;right=$x+$w;top=$y;bottom=$y+$h;key=[int]$mask}
}
foreach($r in 'plan_donjon','signal','ame','sac','pause_donjon','relais_1','relais_2','relais_3','attaque','technique_x','technique_y'){
 if(!$areas.ContainsKey($r)){throw "Missing $r"}
}
if($areas.attaque.key -ne 1 -or $areas.technique_x.key -ne 1024 -or $areas.technique_y.key -ne 2048 -or $areas.pause_donjon.key -ne 8){throw 'Wrong pad button'}
"OK $name, $($areas.Count) non-overlapping in-bounds actions"

