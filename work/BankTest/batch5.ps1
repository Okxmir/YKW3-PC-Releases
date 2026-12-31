param($n,$l,$z,[float]$xx=0,[float]$zz=0)
$ErrorActionPreference='Stop'
./stage5.ps1 $n $l $z $xx $zz
if($l -eq 'fr'){./visitrun.ps1 $n test5desk.txt|ForEach-Object {$_.Line}}else{./alt.ps1 $n test5desk.txt|ForEach-Object {$_.Line}}

