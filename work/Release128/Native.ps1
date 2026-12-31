$ErrorActionPreference='Stop'
$here=$PSScriptRoot;$w=Split-Path $here;$old="$w\Release123\Compiled";$src="$w\Release126"
Set-Location $here
Copy-Item "$old\*.h" $here
$script:body=[IO.File]::ReadAllText("$old\sdl.cpp")
function Replace-Once([string]$from,[string]$to){
 if($script:body.IndexOf($from) -lt 0 -or $script:body.IndexOf($from) -ne $script:body.LastIndexOf($from)){throw $from}
 $script:body=$script:body.Replace($from,$to)
}
$marker='    game_path = s.game_path;'
Replace-Once $marker ($marker+[Environment]::NewLine+(Get-Content startup.inc -Raw))
Replace-Once '    SDL_SetRenderVSync(renderer, s.vsync ? 1 : 0);' '    const bool pacedByDisplay=SDL_SetRenderVSync(renderer,s.vsync ? 1 : 0) && s.vsync;'
Replace-Once '        if(desktop && (desktop->w!=1920' '        if(!safeStart && desktop && (desktop->w!=1920'
Replace-Once 'if (persist) s.save();' 'if (persist && !safeStart) s.save();'
Replace-Once '                    s.save();' '                    if(!safeStart)s.save();'
$marker='    unsigned autoFrames=0,autoEvent=0;'
Replace-Once $marker ($marker+[Environment]::NewLine+(Get-Content vars.inc -Raw))
$marker='        Uint64 observed_swap=0,movie_plane=0;'
Replace-Once $marker ((Get-Content pace.inc -Raw)+[Environment]::NewLine+$marker)
Replace-Once '        bool presented=SDL_RenderPresent(renderer); // paced by vsync' (Get-Content present.inc -Raw)
[IO.File]::WriteAllText("$here\sdl.cpp",$body)
$cmd=Get-Content "$old\BuildUI.cmd"
$cl=$cmd[5].Replace($old,$here).Replace(" -c $here\sdl.cpp"," -I$old -c $here\sdl.cpp")
$link=(Get-Content "$src\Build.cmd"|Where-Object {$_ -like '*link.exe *Engine.exe*'}).Replace("$old\sdl.cpp.obj","$here\sdl.cpp.obj").Replace("$src\Engine.exe","$here\Engine.exe").Replace("$src\Runtime.lib","$here\Runtime.lib").Replace("$src\Runtime.pdb","$here\Runtime.pdb")
if(!$link.Contains("/out:$here\Engine.exe") -or !$cl.Contains("-c $here\sdl.cpp") -or !$link.Contains("$here\sdl.cpp.obj")){throw 'Wrong target'}
@($cmd[0..2];$cl;$cmd[2];$link;'exit /b %errorlevel%')|Set-Content "$here\Build.cmd" -Encoding ASCII
Push-Location "$w\SingleROM\obj";try{& "$here\Build.cmd";if($LASTEXITCODE){throw 'build'}}finally{Pop-Location}
