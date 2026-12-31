param([string]$Build="$PSScriptRoot\build", [int]$Jobs=6)
$ErrorActionPreference='Stop'
$Build=[IO.Path]::GetFullPath($Build)
$rel="$PSScriptRoot\work\Release136"
& "$PSScriptRoot\Engine.ps1" -Build $Build -Jobs $Jobs
& "$rel\BuildLauncher.ps1" -Build $Build
& powershell.exe -NoProfile -File "$rel\Verify.ps1" "$Build"
if($LASTEXITCODE){throw 'Launcher verification failed'}
& python -B "$PSScriptRoot\Reconstruction\codec.py" --prepare
if($LASTEXITCODE){throw 'Decoder generation failed'}
$src="$PSScriptRoot\work\sources\clockwork"
foreach($part in 'Builder','sdk','Licenses','Readme.txt'){Copy-Item "$rel\Fresh\$part" $Build -Recurse -Force}
Push-Location $Build
try{
 & cl.exe /nologo /std:c++20 /utf-8 /EHsc /O2 /MD /LD "/I$src\runtime\src" "/I$src\runtime\src\video" "/I$src\runtime\include" "/I$PSScriptRoot\work\build" "$PSScriptRoot\Reconstruction\src\codec.cpp" "$src\runtime\src\level5.cpp" /Fe:Builder\codec.dll
 if($LASTEXITCODE){throw 'HD decoder build failed'}
}finally{Pop-Location}
