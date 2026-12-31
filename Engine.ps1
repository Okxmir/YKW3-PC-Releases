param([string]$Build="$PSScriptRoot\build", [int]$Jobs=6)
$ErrorActionPreference='Stop'
if(!$env:VCPKG_ROOT){throw 'Set VCPKG_ROOT first'}
$src=Join-Path $PSScriptRoot 'work\SingleROM\Host'
& cmake -S $src -B $Build -G Ninja -DCMAKE_BUILD_TYPE=Release "-DCMAKE_TOOLCHAIN_FILE=$env:VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake" -DVCPKG_TARGET_TRIPLET=x64-windows '-DCMAKE_CXX_FLAGS=/EHsc /utf-8 /D_CRT_SECURE_NO_WARNINGS' '-DCMAKE_C_FLAGS=/bigobj /utf-8 /D_CRT_SECURE_NO_WARNINGS'
if($LASTEXITCODE){throw 'CMake configure failed'}
& cmake --build $Build --target clockwork --parallel $Jobs
if($LASTEXITCODE){throw 'Engine build failed'}
