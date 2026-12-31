$ErrorActionPreference='Stop'
$w=Split-Path $PSScriptRoot
$ld="$w/Dungeons/InfiniteInferno"
$b=$PSScriptRoot
$obj="$w/SingleROM/obj"
$proc=Start-Process -FilePath $env:ComSpec -ArgumentList "/d /c $b\build.cmd" -WorkingDirectory $obj -WindowStyle Hidden -PassThru -RedirectStandardOutput "$b/build.log" -RedirectStandardError "$b/build.err";$proc.WaitForExit();$proc.ExitCode;Get-Content "$b/build.log","$b/build.err" -Tail 7;if($proc.ExitCode){throw 'build failed'}
$proc=Start-Process -FilePath $env:ComSpec -ArgumentList "/d /c $b\check.cmd" -WorkingDirectory $obj -WindowStyle Hidden -PassThru -RedirectStandardOutput "$b/check.log" -RedirectStandardError "$b/check.err";$proc.WaitForExit();$proc.ExitCode;Get-Content "$b/check.log","$b/check.err" -Tail 7;if($proc.ExitCode){throw 'build failed'}
$env:Path="$obj;$env:Path"
$traces=@(foreach($dir in "$w/essais/PadNav105FinalFR4","$w/essais/PadNav105FinalEN4","$ld/Trials/Guard8FR4","$ld/Trials/Guard08Final2","$b/Base5","$b/Nav"){
Get-ChildItem "$dir/*.zones" |Where-Object {$_.BaseName -notlike "adapt*" -and (Get-Content $_.FullName -First 1) -in @("combat","ciblage","placement","choix_combat","charge","purification","victoire","attaque","preparation_combat","objets_combat","donner_objet")} |ForEach-Object {[IO.Path]::ChangeExtension($_.FullName,'tsv')}
})
& "$b/check.exe" @traces; if($LASTEXITCODE){throw 'Regression'}
$env:Path="$obj;$env:Path"
$traces=@(Get-ChildItem "$ld/Trials" -Directory -Filter 'Guard*'|ForEach-Object {Get-ChildItem $_.FullName -Filter '*.zones' -File}|Where-Object {$_.BaseName -notlike "adapt*" -and (Get-Content $_.FullName -First 1) -in @("combat","ciblage","placement","choix_combat","charge","purification","victoire","attaque","preparation_combat","objets_combat","donner_objet")} |ForEach-Object {[IO.Path]::ChangeExtension($_.FullName,'tsv')})
$traces.Count; $traces |ForEach-Object {(Split-Path (Split-Path $_) -Leaf).Substring(0,7)}|Sort-Object -Unique
for($j=0;$j -lt $traces.Count;$j+=80){
    $paths=@("$w/essais/PadNav105FinalFR4/initial.tsv","$ld/Trials/Guard8FR4/combat.tsv","$b/Base5/ready.tsv")+$traces[$j..([math]::Min($j+79,$traces.Count-1))]
    & "$b/check.exe" @paths
    if($LASTEXITCODE){throw "failed on batch $j"}
}

$proc=Start-Process -FilePath $env:ComSpec -ArgumentList "/d /c $b\check-nav.cmd" -WorkingDirectory $b -WindowStyle Hidden -PassThru -RedirectStandardOutput "$b/nav.log" -RedirectStandardError "$b/nav.err";$proc.WaitForExit();$proc.ExitCode;Get-Content "$b/nav.log","$b/nav.err" -Tail 4;if($proc.ExitCode){throw 'Controller tests failed'}
