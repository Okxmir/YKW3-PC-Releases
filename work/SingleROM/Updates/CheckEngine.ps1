param([string]$Destination,[string]$Release,[string]$OldEngine,[string]$Existing)
$ErrorActionPreference='Stop'
if(Test-Path $Destination){throw 'Use a new folder'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::ExtractToDirectory("$Release\YKW3-PC-Builder.zip",$Destination)
Copy-Item $OldEngine "$Destination\Engine.exe" -Force
$script:requests=@()
$read=[Func[string,int,byte[]]]{param($path,$max)
    $script:requests+=$path
    return ,([IO.File]::ReadAllBytes((Join-Path $Release ([IO.Path]::GetFileName($path)))))
}
$report=[Action[string,int]]{param($msg,$n)Write-Host $msg}
$type=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Destination\Launcher.exe")).GetType('Updater')
$flags=[Reflection.BindingFlags]'Instance,NonPublic'
$updater=[Activator]::CreateInstance($type,$flags,$null,@($Destination,$read,$report),$null)
$type.GetField('Current',$flags).SetValue($updater,[Version]'0.9.9')
$manifest=[IO.File]::ReadAllBytes("$Release\Update.txt")
$next=$type.GetMethod('Newer',$flags).Invoke($updater,(,$manifest))
$type.GetMethod('Install',$flags).Invoke($updater,(,$next))
if($script:requests.Count -ne 1 -or $script:requests[0] -ne 'download/v1.0.0/Engine.zip'){throw 'Unexpected download'}
foreach($line in Get-Content "$Destination\SHA256SUMS.txt"){
    $sha,$file=$line -split '  ',2
    if((Get-FileHash "$Destination\$file").Hash -ne $sha){throw $file}
}
Write-Output "Engine only verified $script:requests"
New-Item -ItemType Directory "$Destination\Data"|Out-Null
Copy-Item "$Existing\Data\modules" "$Destination\Data" -Recurse
Copy-Item "$Existing\Data\LastGame.txt","$Existing\Data\settings.ini" "$Destination\Data"
$before=Get-ChildItem "$Destination\Data" -Recurse -File|Get-FileHash
$proc=Start-Process "$Destination\Launcher.exe" -WorkingDirectory $Destination -PassThru -WindowStyle Hidden
for($i=0;$i -lt 70;$i++){
    Start-Sleep -Milliseconds 180
    $proc.Refresh()
    if($proc.MainWindowTitle -like '*PC Launcher*v1.0.0*'){break}
}
Write-Output $proc.MainWindowTitle
if($proc.MainWindowTitle -notlike '*PC Launcher*v1.0.0*'){throw 'Missing existing profile'}
if(!$proc.CloseMainWindow() -or !$proc.WaitForExit(5000)){throw "Window close failed"}
foreach($item in $before){if((Get-FileHash -LiteralPath $item.Path).Hash -ne $item.Hash){throw 'Data modified'}}
if(Test-Path "$Destination\Data\Build.log"){throw 'Unexpected rebuild'}
'Existing French profile and compiled module preserved'
