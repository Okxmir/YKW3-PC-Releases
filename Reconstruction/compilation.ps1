param(
  [ValidateSet('jeu','images','films','textures','tout')] [string]$Cible = 'tout',
  [ValidateRange(1,24)] [int]$Taches = 8
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$racine = (Get-Location).Path
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 Microsoft.VisualStudio.Component.VC.CMake.Project -property installationPath
if (-not $vs) { throw 'MSVC and Visual Studio’s Cmake tools are required.' }
Import-Module -Name "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
$env:VCPKG_DISABLE_METRICS = '1'
$vcpkg = if ($env:YKW3_VCPKG) { $env:YKW3_VCPKG } else { Join-Path $racine 'work\outils\vcpkg' }
$py = if ($env:YKW3_PYTHON) { $env:YKW3_PYTHON } else { 'python' }
$src = "$racine\work\sources\clockwork"
$out = "$racine\work\build"
New-Item -ItemType Directory -Force -Path $out | Out-Null
if ($Cible -in @('images','tout')) {
  & $py "$PSScriptRoot\codec.py" --prepare
  if ($LASTEXITCODE) {throw 'Preparation of the decoder'}
  Push-Location $out
  try {
    & cl.exe /nologo /std:c++20 /utf-8 /EHsc /O2 /MD /LD "/I$src\runtime\src" "/I$src\runtime\src\video" "/I$src\runtime\include" "/I$out" "$PSScriptRoot\src\codec.cpp" "$src\runtime\src\level5.cpp" /Fe:codec.dll
    if ($LASTEXITCODE) { throw 'Decoder compilation failed' }
  } finally { Pop-Location }
}
if ($Cible -ne 'images') {
  & $py -X utf8 "$PSScriptRoot\multilingual_core.py"
  if ($LASTEXITCODE) {throw 'Control of publishing sources'}
  & cmake.exe -S "$src" -B "$out" -G Ninja '-DCMAKE_BUILD_TYPE=Release' "-DCMAKE_TOOLCHAIN_FILE=$vcpkg\scripts\buildsystems\vcpkg.cmake" '-DVCPKG_TARGET_TRIPLET=x64-windows' "-DYW3_EUR_GENERATED_DIR=$racine\work\genere" '-DCMAKE_CXX_FLAGS=/EHsc /utf-8 /D_CRT_SECURE_NO_WARNINGS' '-DCMAKE_C_FLAGS=/bigobj /utf-8 /D_CRT_SECURE_NO_WARNINGS'
  if ($LASTEXITCODE) {throw 'CMake configuration failed'}
  $target = if ($Cible -eq 'films') { 'controlemov' } elseif ($Cible -eq 'textures') { 'controletex' } else { 'yw3_eur' }
  & cmake.exe --build "$out" --config Release --target $target --parallel $Taches
  if ($LASTEXITCODE) { throw 'Game compilation failed' }
}
