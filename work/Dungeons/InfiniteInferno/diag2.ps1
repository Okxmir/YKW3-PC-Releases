# Rebuild one object for logging in an isolated test-only module.
$ErrorActionPreference='Stop'
$factory='D:\YoKaiWatch3-1080p\Verifications\Dungeons\Limbes-lab\ModuleFactory'
$build=(Resolve-Path "$factory/Data/Work/x64-it-*").Path
$cc=(Resolve-Path "$factory/Data/Compiler/zig-*/zig.exe").Path
$env:ZIG_GLOBAL_CACHE_DIR="$factory/Data/Compiler/cache"
$dst="$PSScriptRoot/Trials/Diagnostic2"
if(!(Test-Path -LiteralPath $dst)){New-Item -ItemType Directory $dst|Out-Null}
$mod="$dst/yw3_eur_it.dll"
$src=[IO.File]::ReadAllText("$build/c/recomp_006b.c")
$report='fprintf(stderr,"Limbes command=%08x selected=%08x actor=%08x flags=%08x,%08x\n",rd32(ctx->r[7]+3436),ctx->r[0],ctx->r[7],rd32(0x006b9608),rd32(0x006b960c));fflush(stderr);'
if(!$src.Contains('/* 006b9170:')){throw 'Wrong source'}
[IO.File]::WriteAllText("$dst/inspect.c",("#include <stdio.h>"+[Environment]::NewLine+$src.Replace('/* 006b9170:',"$report /* 006b9170:")))
$act=[IO.File]::ReadAllText("$build/c/recomp_0069.c")
$report='fprintf(stderr,"Limbes ev %08x",ctx->r[1]);for(int i=0;i<32;++i)fprintf(stderr," %08x",rd32(ctx->r[5]+i*4)); fprintf(stderr,"\n");fflush(stderr);'
[IO.File]::WriteAllText("$dst/actions.c",("#include <stdio.h>"+[Environment]::NewLine+$act.Replace('/* 00696920:',"$report /* 00696920:")))
Push-Location $dst
try{
 & $cc cc -c -O1 -g0 -ffp-contract=off -fwrapv -w "-I$factory/sdk" "-I$build/c" inspect.c -o inspect.o
 if($LASTEXITCODE){throw 'Diagnostic compile failed'}
 & $cc cc -c -O1 -g0 -ffp-contract=off -fwrapv -w "-I$factory/sdk" "-I$build/c" actions.c -o actions.o
 if($LASTEXITCODE){throw 'Diagnostic compile failed'}
 $items=Get-Content "$build/objects.rsp" | ForEach-Object { if($_ -eq 'recomp_006b.o'){'inspect.o'}elseif($_ -eq 'recomp_0069.o'){'actions.o'}else{'"'+(Join-Path $build $_).Replace('\','/')+'"'} }
 $items|Set-Content objects.rsp -Encoding ascii
 & $cc cc -shared -O1 -s -o $mod '@objects.rsp'
 if($LASTEXITCODE){throw 'Diagnostic link failed'}
 (Get-FileHash $mod).Hash|Set-Content "$mod.sha256" -NoNewline -Encoding ascii
}finally{Pop-Location}
