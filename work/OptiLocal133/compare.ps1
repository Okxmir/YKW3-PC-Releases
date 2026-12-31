param($first='Reference',$second='Optimized',$scale=5,$hd=0,$run='A')
$ErrorActionPreference='Stop'
$env:YW2_SCALE="$scale"
foreach($v in $first,$second){
 $folder="$run-$v"
 $result=./bench.ps1 $v -hd $hd -scale $scale -name $folder
 $id=[int]($result.Split(' ')[-1])
 $process=Get-Process -Id $id
 if(!$process.WaitForExit(210000)){throw 'timeout'}
 if($process.ExitCode -or !(Test-Path "$folder/batches.tsv")){throw "check $folder"}
 Get-Content "$folder/batches.tsv" -Last 2
}
