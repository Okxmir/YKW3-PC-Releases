param($scale=9,$label="Second",[int]$cores=0)
$ErrorActionPreference='Stop'
$env:YW2_SCALE="$scale"
foreach($key in 'Test','Base'){
 $folder="$label$key$scale"
 $variant=if($key -eq 'Base'){'base'}else{'TrialCheck\Game.b8d3029a172acf74'}
 $result=./bench.ps1 $variant -scale $scale -name $folder
 $process=Get-Process -Id ([int]($result.Split(' ')[-1]))
 if($cores){$process.ProcessorAffinity=[IntPtr]$cores}
 if(!$process.WaitForExit(210000)){throw 'timeout'}
 if($process.ExitCode -or !(Test-Path "$folder/world.png")){throw "check $folder"}
 Get-Content "$folder/jeu.log" -Tail 4
}
