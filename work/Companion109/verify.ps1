$ErrorActionPreference='Stop'
$env:Path="$(Split-Path $PSScriptRoot)\SingleROM\obj;$env:Path"
$runs=@{
  ClickFR='08acba03eb72adca'
  ConfirmEN='18778e32ccde596c'
  ConfirmDE='f56b517b2fc8f657'
  ConfirmIT='639a4f1d305de0d9'
  ConfirmES='3223f89931558a86'
}
$traces=foreach($name in $runs.Keys){
  $dir=Join-Path $PSScriptRoot $name
  foreach($state in 'more','others'){
    $zones=Get-Content "$dir/$state.zones"
    if($zones.Count -ne 2 -or $zones[0] -ne 'compagnon' -or
       $zones[1] -ne 'compagnon 0 0 320 240 210 40.5 212 159 0'){throw "$name $state bounds"}
    if(!(Select-String -Path "$dir/$state.tsv" -SimpleMatch $runs[$name] -Quiet)){throw "$name $state sheet"}
  }
  if((Get-Content "$dir/back.zones" -First 1) -ne 'exploration'){throw "$name back"}
  Write-Host "$name OK"
  (Get-ChildItem "$dir" -Filter '*.tsv'|Where-Object {$_.BaseName -ne 'ecran'}).FullName
}
& "$PSScriptRoot/check.exe" @traces
if($LASTEXITCODE){throw 'Renderer test failed'}
