# Local test support for the five editions of the Infinite Inferno.
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$src='D:\YoKaiWatch3-1080p\Verifications\YKW3-1.0.4'
$factory='D:\YoKaiWatch3-1080p\Verifications\Dungeons\Limbes-lab\ModuleFactory'
if(!(Test-Path -LiteralPath $factory)){
 New-Item -ItemType Directory -Path "$factory\Data\Compiler"|Out-Null
 Copy-Item -LiteralPath "$src\Builder.exe","$src\sdk","$src\tools" -Destination $factory -Recurse
 Copy-Item -LiteralPath "$src\Data\modules" -Destination "$factory\Data" -Recurse
 Copy-Item -LiteralPath "$root\work\partage01\zig.zip" -Destination "$factory\Data\Compiler"
}
if((Get-FileHash -LiteralPath "$factory\Data\Compiler\zig.zip").Hash -ne 'D859994725EF9402381E557C60BB57497215682E355204D754EE3DF75EE3C158'){throw "Build kit check failed"}
foreach($pair in @(@('en','Europe*'),@('de','Germany*'),@('it','Italy*'),@('es','Spain*'))){
 $lg=$pair[0];$cart=Get-ChildItem -LiteralPath $root -File -Filter ('Yo-Kai Watch 3 ('+$pair[1]+'.3ds')
 if(@($cart).Count -ne 1){throw "No unique source for $lg"}
 $module="$factory\Data\modules\yw3_eur_$lg.dll"
 if(!(Test-Path -LiteralPath $module)){
  Write-Output "Compiling test module $lg"
  $job=Start-Process -FilePath "$factory\Builder.exe" -WorkingDirectory $factory -ArgumentList ('--prepare "'+$cart.FullName+'" --original') -PassThru -WindowStyle Hidden
  try{$job.PriorityClass='BelowNormal'}catch{}
  $job.WaitForExit()
  if($job.ExitCode -ne 0){Get-Content -LiteralPath "$factory\Data\Build.log" -Tail 10;throw "Could not build $lg ($($job.ExitCode))"}
 }
 if((Get-FileHash -LiteralPath $module).Hash -ne (Get-Content -LiteralPath "$module.sha256" -Raw)){throw "Module $lg checksum mismatch"}
 Write-Output "$lg ready"
}
