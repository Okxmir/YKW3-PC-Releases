$ErrorActionPreference='Stop'
& ../Release125/CheckAssets.ps1
python ../Release125/Updates/verify.py 1.0.25 ../Release125/Final
if($LASTEXITCODE){throw 'baseline'}
Copy-Item ../Release125/Updates . -Recurse
Copy-Item ../Release125/Verify.ps1,../Release125/Route.txt,../Release125/Smoke.ps1 .
foreach($s in 'PublicUpgrade','CheckAssets','CheckPublic'){
 (Get-Content "../Release125/$s.ps1" -Raw).Replace('Release125','Release126').Replace('Release124','Release125').Replace('FromPublic124','FromPublic125').Replace('1.0.25','1.0.26').Replace('1.0.24','1.0.25')|Set-Content "$s.ps1" -Encoding ASCII
}
[IO.Compression.ZipFile]::ExtractToDirectory("$PSScriptRoot\..\Release125\Final\YKW3-PC-Builder.zip","$PSScriptRoot\FromPublic125")
