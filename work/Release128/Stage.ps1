$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
Copy-Item ../Release127/Updates . -Recurse
Copy-Item ../Release127/Verify.ps1,../Release127/Check.ps1 .
foreach($n in '124','126','127'){
 python "../Release$n/Updates/verify.py" ("1.0."+$n.Substring(1)) "../Release$n/Final"
 if($LASTEXITCODE){throw "baseline $n"}
 [IO.Compression.ZipFile]::ExtractToDirectory("$PSScriptRoot/../Release$n/Final/YKW3-PC-Builder.zip","$PSScriptRoot/FromPublic$n")
}
(Get-Content ../Release127/Package.ps1 -Raw).Replace('FromPublic126','FromPublic127').Replace('Release126','Release127').Replace('1.0.27','1.0.28').Replace('5A68D27C52E4AB8DC68130793044B0866D0AD8B00B82EC02518FA2E736CED0EF','980DA1E0693572BE70B4CE3E6F06A95A4290FB3BCA777D174D6B58A147FA964A').Replace('../Release127/TestFR/PadTest.exe','./GermanHD/PadTest.exe')|Set-Content Package.ps1 -Encoding ASCII
if((Get-FileHash GermanSafe/PadTest.exe).Hash -ne (Get-FileHash Engine.exe).Hash){throw 'Mismatch'}
& ./Package.ps1
$upgrade=(Get-Content ../Release127/UpdateLocal.ps1 -Raw).Replace('Release127','Release128').Replace('1.0.27','1.0.28')
$upgrade.Replace('1.0.25','1.0.27')|Set-Content UpdateLocal.ps1 -Encoding ASCII
(Get-Content ../Release127/Local.ps1 -Raw).Replace('Before127-','Before128-').Replace('566A2F901476C8EF7BFF1770B88073620C8AB2A66F3391E353C58D62AA5C11D0','00F7E29218563BFBACB07138D2B0A17F23D4DFCF4260BE0886299A3C06E730B4').Replace('EDB46E906ADC8F5FE50DE1E407D7B298E4F0F67097B967B7FAC4F3F291DBDDBE','5A68D27C52E4AB8DC68130793044B0866D0AD8B00B82EC02518FA2E736CED0EF')|Set-Content Local.ps1 -Encoding ASCII
foreach($n in '124','126','127'){
 $upgrade.Replace('D:/YoKaiWatch3-1080p/Test-HUD-HD','$r/FromPublic'+$n).Replace('1.0.25','1.0.'+$n.Substring(1)) |Set-Content "Upgrade$n.ps1" -Encoding ASCII
 powershell.exe -NoProfile -File "./Upgrade$n.ps1"
 if($LASTEXITCODE){throw "upgrade $n"}
 powershell.exe -NoProfile -File ./Verify.ps1 "$PSScriptRoot\FromPublic$n"
 if($LASTEXITCODE){throw "verify $n"}
}
powershell.exe -NoProfile -File ./TestExit.ps1 "$PSScriptRoot\FromPublic124"
if($LASTEXITCODE){throw 'exit'}
powershell.exe -STA -NoProfile -File ./Check.ps1 "$PSScriptRoot\FromPublic124"
if($LASTEXITCODE){throw 'display'}
Copy-Item ./Final/YKW3-PC-Builder.zip ./YKW3-PC-1.0.28-Test.zip
