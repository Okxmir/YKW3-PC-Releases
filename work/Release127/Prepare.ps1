$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
Copy-Item ../Release126/Updates . -Recurse
Copy-Item ../Release126/Verify.ps1 .
python ../Release126/Updates/verify.py 1.0.26 ../Release126/Published
if($LASTEXITCODE){throw 'baseline'}
[IO.Compression.ZipFile]::ExtractToDirectory("$PSScriptRoot/../Release126/Published/YKW3-PC-Builder.zip","$PSScriptRoot/FromPublic126")
(Get-Content ../Release126/Package.ps1 -Raw).Replace('FromPublic125','FromPublic126').Replace('Release125','Release126').Replace('1.0.26','1.0.27').Replace('./TestFR/PadTest.exe','../Release126/TestFR/PadTest.exe')|Set-Content Package.ps1 -Encoding ASCII
& ./Package.ps1
if((Get-FileHash Final/Engine.zip).Hash -ne (Get-FileHash ../Release126/Final/Engine.zip).Hash){throw 'Engine changed'}
$upgrade=(Get-Content ../Release126/PublicUpgrade.ps1 -Raw).Replace('Release126','Release127').Replace('1.0.26','1.0.27')
$upgrade.Replace('FromPublic125','FromPublic126').Replace('1.0.25','1.0.26').Replace('Count -ne 2','Count -ne 1').Replace("-notcontains 'download/v1.0.27/Engine.zip'","-contains 'download/v1.0.27/Engine.zip'").Replace('Launcher and Engine verified','Launcher verified')|Set-Content PublicUpgrade.ps1 -Encoding ASCII
$upgrade.Replace('$r/FromPublic125','D:/YoKaiWatch3-1080p/Test-HUD-HD')|Set-Content UpdateLocal.ps1 -Encoding ASCII
(Get-Content ../Release125/Local.ps1 -Raw).Replace('Before125-','Before127-').Replace('73FB2B1F74A836FDFA66C0D991CE771C0F0493F1384BD812259E088B437EFB61','566A2F901476C8EF7BFF1770B88073620C8AB2A66F3391E353C58D62AA5C11D0').Replace('C6C102BEDFDD8885B93BC4174356009D525E53661B0B8441C184FB00A6299DFE','EDB46E906ADC8F5FE50DE1E407D7B298E4F0F67097B967B7FAC4F3F291DBDDBE')|Set-Content Local.ps1 -Encoding ASCII
powershell.exe -NoProfile -File ./PublicUpgrade.ps1
if($LASTEXITCODE){throw 'upgrade'}
foreach($sub in 'Fresh','FromPublic126'){
 powershell.exe -NoProfile -File ./Verify.ps1 "$PSScriptRoot\$sub"
 if($LASTEXITCODE){throw 'verify'}
}
powershell.exe -STA -NoProfile -File ./Check.ps1 "$PSScriptRoot\FromPublic126"
if($LASTEXITCODE){throw 'display'}
