param([switch]$Draft)
$ErrorActionPreference='Stop'
$repo='Okxmir/YKW3-PC-Releases'
$r=gh release view v1.0.31 -R $repo --json assets,tagName,isDraft,isPrerelease,url|ConvertFrom-Json
if($LASTEXITCODE -or $r.tagName -cne 'v1.0.31' -or ($r.isDraft -ne $Draft.IsPresent) -or $r.isPrerelease -or $r.assets.Count -ne 5){throw 'Wrong release'}
foreach($n in 'Engine.zip','Launcher.zip','Tools.zip','Update.txt','YKW3-PC-Builder.zip'){
    $asset=@($r.assets|Where-Object {$_.name -ceq $n})
    $f=Get-Item -LiteralPath "$PSScriptRoot\Final\$n"
    if($asset.Count -ne 1 -or $asset[0].state -ne 'uploaded' -or $asset[0].size -ne $f.Length -or $asset[0].digest -ne ('sha256:'+(Get-FileHash $f.FullName).Hash)){throw "Asset check failed $n"}
    "Verified $n"
}
$r.url




