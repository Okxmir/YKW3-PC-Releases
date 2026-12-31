$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$engine=(Get-FileHash ./Engine.exe).Hash
if($engine -ne '41ECC1A18ADD1BA28F4F1B0EB2AFFB7F608E7E956F0C5987B29D3E20B5254778' -or $engine -ne (Get-FileHash ../Release135/Fresh/Engine.exe).Hash){throw 'Engine must match v1.0.35'}
if((Get-FileHash Launcher.exe).Hash -eq (Get-FileHash ../Release135/Fresh/Launcher.exe).Hash){throw 'Missing launcher change'}
$baseline=Get-Content ../Release135/Fresh/SHA256SUMS.txt
foreach($line in $baseline){
    $hash,$name=$line -split '  ',2
    if((Get-FileHash -LiteralPath "../Release135/Fresh/$name").Hash -ne $hash){throw $name}
}
New-Item -ItemType Directory Kit|Out-Null
foreach($name in (Get-Content Updates/Files.txt)){
    $src=switch($name){
        'Launcher.exe' {'./Launcher.exe'}
        'Builder.exe' {'./Launcher.exe'}
        'Engine.exe' {'./Engine.exe'}
        'Readme.txt' {'../Release135/Fresh/Readme.txt'}
        default {"../Release135/Fresh/$name"}
    }
    [IO.Directory]::CreateDirectory((Split-Path "$PSScriptRoot/Kit/$name"))|Out-Null
    Copy-Item -LiteralPath $src -Destination "Kit/$name"
}
python Updates/release.py 1.0.36 Final
if($LASTEXITCODE){throw 'build failed'}
python Updates/verify.py 1.0.36 Final
if($LASTEXITCODE){throw 'verify failed'}
if((Get-FileHash Final/Tools.zip).Hash -ne (Get-FileHash ../Release135/Published/Tools.zip).Hash){throw 'Tools changed'}
foreach($name in (Get-Content Updates/Files.txt)){
 if($name -in @('Launcher.exe','Builder.exe')){continue}
 if((Get-FileHash "Kit/$name").Hash -ne (Get-FileHash "../Release135/Fresh/$name").Hash){throw "Unexpected file change $name"}
}
[IO.Compression.ZipFile]::ExtractToDirectory("$PSScriptRoot/Final/YKW3-PC-Builder.zip","$PSScriptRoot/Fresh")











