$ErrorActionPreference='Stop'
$target=(Resolve-Path -LiteralPath 'D:\YoKaiWatch3-1080p\Test-HUD-HD').Path
if ($target -ne 'D:\YoKaiWatch3-1080p\Test-HUD-HD' -or !(Test-Path -LiteralPath "$target\Data\Offline.txt")){throw 'Wrong target'}
$backup=Join-Path $target ('BeforePadEight-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$names='Engine.exe','Launcher.exe'
$old=@{'Engine.exe'='3A9ED16764A48FDFA13E6B8BDE84DEFC7B3F2C04FE95710807FA1B5C337BDB30';'Launcher.exe'='2DED0990C588BB1863A07ABAEE121043DEB6FA301F705C74B1A923C298AB30BE'}
$new=@{'Engine.exe'='C6C102BEDFDD8885B93BC4174356009D525E53661B0B8441C184FB00A6299DFE';'Launcher.exe'='73FB2B1F74A836FDFA66C0D991CE771C0F0493F1384BD812259E088B437EFB61'}
New-Item -ItemType Directory -Path $backup | Out-Null
foreach($name in $names){
    Copy-Item -LiteralPath "$PSScriptRoot\$name" -Destination "$backup\$name.new"
    if((Get-FileHash -LiteralPath "$backup\$name.new").Hash -ne $new[$name]){throw "Staging mismatch $name"}
    if((Get-FileHash -LiteralPath "$target\$name").Hash -ne $old[$name]){throw "Different original $name"}
}
if(Get-Process |Where-Object {$_.Path -like "$target\*"}){throw 'Test in use'}
$installed=@()
try {
    foreach($name in $names){
        [IO.File]::Replace("$backup\$name.new","$target\$name","$backup\$name")
        $installed+=$name
    }
    foreach($name in $names){
        if((Get-FileHash -LiteralPath "$target\$name").Hash -ne $new[$name] -or (Get-FileHash -LiteralPath "$backup\$name").Hash -ne $old[$name]){throw "Install mismatch $name"}
        "OK $target\$name"
    }
    "Backup $backup"
} catch {
    foreach($name in $installed){[IO.File]::Replace("$backup\$name","$target\$name","$backup\$name.failed")}
    throw
}
