param([string]$Name,[string]$Package='', [string]$Actions='wait 70;shot entry;hold up 50;wait 22;shot north;quit',[string]$Source='BingoFinalFR',[switch]$Stock,[string]$Lang='fr',[string]$Progress='',[switch]$Diagnostic,[switch]$Diagnostic2,[switch]$LabDrive,[int]$LimitSeconds=475,[switch]$LogicOnly,[switch]$Resume,[string]$InstalledRoot='')
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$trial="$PSScriptRoot/Trials/$Name"
if($LabDrive){$trial="D:/YoKaiWatch3-1080p/Verifications/Dungeons/Limbes-lab/Trials/$Name"}
if($Name -notmatch '^[\w-]+$' -or (Test-Path $trial)){throw 'Use new test name'}
$d=New-Item -ItemType Directory "$trial/profil"
$src="$root/work/essais/$Source/profil"
. "$PSScriptRoot/profiles.ps1"
$ed=Get-LimbesEdition $Lang
if($InstalledRoot){
 if($Package -or $Diagnostic -or $Diagnostic2){throw 'Use a single source for the test.'}
 $InstalledRoot=(Resolve-Path -LiteralPath $InstalledRoot).Path
 $PrivateModules="$InstalledRoot/Data/modules"
 $Package="$InstalledRoot/Data/mods/$($ed.GameId)/romfs"
 if(!(Test-Path -LiteralPath "$Package/yw_a.fa") -or !(Test-Path -LiteralPath "$Package/yw_lg_$Lang.fa")){throw 'Missing installed files'}
 if(!(Test-Path -LiteralPath "$PrivateModules/$($ed.Module)")){throw 'Missing module'}
}
if($Progress){$src=$Progress}
Copy-LimbesProgress $src $d.FullName $ed
if($Diagnostic2){$PrivateModules="$PSScriptRoot/Trials/Diagnostic2"}
if($Diagnostic){$PrivateModules="$PSScriptRoot/Trials/Diagnostic"}
New-Item -ItemType Junction -Path "$d/modules" -Target $PrivateModules|Out-Null
if($LogicOnly){New-Item -ItemType Directory -Path "$trial/Packs"|Out-Null}
elseif($InstalledRoot){New-Item -ItemType Junction -Path "$trial/Packs" -Target "$InstalledRoot/Assets" |Out-Null}
else{New-LimbesPackLinks "$trial/Packs" @($Lang)}
if($Package){
 New-Item -ItemType Directory "$d/mods/$($ed.GameId)" |Out-Null;New-Item -ItemType Junction -Path "$d/mods/$($ed.GameId)/romfs" -Target $Package|Out-Null
 
}
# A resumed profile may have been recorded without HD packs.
# Do not inherit its graphics overrides or duplicate settings.
$config=Get-Content "$src/settings.ini" | Where-Object {$_ -notmatch '^(language|frame_interpolation|resolution|hd_movies|hd_textures|volume|fullscreen)='}
$config+=@(('language='+$ed.Index),'frame_interpolation=0','volume=0','fullscreen=0','hd_movies=0')
if($LogicOnly){$config+=@('hd_textures=0','resolution=1')}else{$config+=@('hd_textures=1','resolution=5')}
$config | Set-Content "$d/settings.ini" -Encoding ascii
$env:YKW3_TEST_DATA=$d.FullName;$env:YW2_CONTROL=$trial;$env:CIRCLE_READS="$trial/reads.log";$env:YKW3_PACKS=(Resolve-Path "$trial/Packs").Path
$intro=(Get-Content "$root/work/essais/BingoFinalFR/cmd" -First 14) -replace 'until titre 5000','until titre 8500'
if($InstalledRoot){
 # On cold disk reads the title screen can be visible long before its
 # buttons become responsive. Synchronize on the actual journal.
 $intro=$intro -replace 'until titre 8500','until titre 14700' -replace 'until journal 512','until journal 4650'
 $intro[4]='wait 144'
}
if($Resume){$intro=$intro[0..7]+@('shot journal','hold a 12','wait 180','shot loaded')}
($intro+($Actions.Split(';')))|Set-Content "$trial/cmd" -Encoding ascii
$obj="$root/work/SingleROM/obj";$exe=if($Stock){'clockwork.exe'}else{'CircleLab.exe'}
if($InstalledRoot){$obj=$InstalledRoot;$exe='Engine.exe'}
$p=Start-Process "$obj/$exe" -ArgumentList "--play `"$($ed.Cartridge)`"" -WorkingDirectory $obj -WindowStyle Hidden -RedirectStandardError "$trial/jeu.log" -RedirectStandardOutput "$trial/stdout.log" -PassThru
if(!$p.WaitForExit($LimitSeconds*1000)){New-Item -ItemType File -Path "$d/fin";throw "Time limit"}
$p.ExitCode;Get-Content "$trial/jeu.log" -Tail 4


