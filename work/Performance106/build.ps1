$ErrorActionPreference='Stop'
$out=$PSScriptRoot
$obj=(Resolve-Path "$out/../SingleROM/obj").Path
$ninja=(Select-String '^CMAKE_MAKE_PROGRAM:FILEPATH=' "$obj/CMakeCache.txt").Line.Split('=')[1]
$commands=& $ninja -C $obj -t commands clockwork.exe
$link=($commands[-1] -split ' --manifests  -- ')[1].Split(' && ')[0]
$script=@('@echo off','call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul','if errorlevel 1 exit /b 1')
foreach($part in @('dump','video\remaster','video\gpu\gpu')){
    $item="CMakeFiles\runtime.dir\runtime\src\$part.cpp.obj"
    $target=Join-Path $out (Split-Path $item -Leaf)
    $cl=@($commands|Where-Object {$_.Contains("/Fo$item")})
    if ($cl.Count -ne 1 -or !$link.Contains($item)){throw "missing $part"}
    $script+=$cl[0].Replace($item,$target).Replace('/showIncludes','').Replace('/FdCMakeFiles\runtime.dir\',"/Fd$out\Engine.pdb")
    $script+='if errorlevel 1 exit /b 1'
    $link=$link.Replace($item,$target)
}
$script+=$link.Replace('out:clockwork.exe',"out:$out\Engine.exe").Replace('implib:clockwork.lib',"implib:$out\Engine.lib").Replace('pdb:clockwork.pdb',"pdb:$out\Engine.pdb")
$script+='exit /b %errorlevel%'
Set-Content -LiteralPath "$out/build.cmd" -Value $script -Encoding Ascii
$proc=Start-Process -FilePath $env:ComSpec -ArgumentList "/d /c $out\build.cmd" -WorkingDirectory $obj -WindowStyle Hidden -PassThru -RedirectStandardOutput "$out/compile.log" -RedirectStandardError "$out/compile.err"
$proc.PriorityClass='BelowNormal'
$proc.WaitForExit()
Get-Content "$out/compile.log","$out/compile.err" -Tail 10
if ($proc.ExitCode -ne 0){throw "Build error $($proc.ExitCode)"}
