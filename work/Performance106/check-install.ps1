$ErrorActionPreference='Stop'
$out=$PSScriptRoot
$loc=Join-Path $out "InstallCheck"
$stock='FDBF3E1B592627996A449530D06A09F40DC48B2BFF83584CA2C664030429BF16'
$tested='6AB6074179B091345A1DB7A71359C98C3006C3CED283FE874CE18B852A87B724'
$engine=Join-Path $loc 'Engine.exe'
$pending=Join-Path $loc 'Engine.perf106.pending'
$backup=Join-Path $loc 'Engine.pre-performance.bak'
function Write-InstallStatus([string]$message){
    "$(Get-Date -Format s) $message"|Add-Content -LiteralPath "$out/InstallCheck/install.log"
}
function Get-CurrentGame{
    Get-Process -Name Engine -ErrorAction SilentlyContinue |Where-Object Path -eq $engine
}
try{
    if((Get-FileHash $engine).Hash -eq $tested){Write-InstallStatus 'Already active';return}
    if((Get-FileHash "$out/Engine.exe").Hash -ne $tested -or (Get-FileHash "$out/Before/Engine.exe").Hash -ne $stock){throw 'Unexpected build'}
    if((Get-FileHash $engine).Hash -ne $stock -or (Test-Path $backup)){throw 'Installation has changed'}
    if(!(Test-Path $pending)){[IO.File]::Copy("$out/Engine.exe",$pending,$false)}
    if((Get-FileHash $pending).Hash -ne $tested){throw 'Unexpected pending build'}
    # Keep the UI trace from the complete, successful run.
    foreach($name in 'ReadCache.tsv','WarmUI.txt'){
        $src=Join-Path "$out/Fast2/profile" $name
        $target=Join-Path "$loc/Data" $name
        if(!(Test-Path $target)){[IO.File]::Copy($src,$target,$false)}
        if((Get-FileHash $src).Hash -ne (Get-FileHash $target).Hash){throw "Different $name on disk"}
    }
    Write-InstallStatus 'Prepared, waiting for the game to close'
    while($game=Get-CurrentGame){foreach($p in $game){$p.WaitForExit()}}
    for($i=0;$i -lt 12;$i++){
        if((Get-FileHash $engine).Hash -ne $stock -or (Test-Path $backup)){throw 'Installation has changed'}
        if((Get-FileHash $pending).Hash -ne $tested){throw 'Pending build has changed'}
        if(Get-CurrentGame){throw 'Game restarted'}
        try{[IO.File]::Replace($pending,$engine,$backup);break}
        catch [IO.IOException]{if($i -eq 11){throw};Start-Sleep -Milliseconds 250}
    }
    if((Get-FileHash $engine).Hash -ne $tested -or (Get-FileHash $backup).Hash -ne $stock){throw 'Verification failed'}
    Write-InstallStatus 'Installed and verified'
}catch{Write-InstallStatus $_.Exception.Message;throw}
