$ErrorActionPreference='Stop'
$r='C:\Y3src\work\Release136'
$new='C:\Y3src\work/Release136/Final'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Destination="$r/Upgrade135";$script:requests=@()
$read=[Func[string,int,byte[]]]{param($path,$max)
    $script:requests+=$path
    return ,([IO.File]::ReadAllBytes((Join-Path $new ([IO.Path]::GetFileName($path)))))
}
$report=[Action[string,int]]{param($msg,$n)Write-Host $msg}
$type=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Destination\Launcher.exe")).GetType('Updater')
$flags=[Reflection.BindingFlags]'Instance,NonPublic'
$updater=[Activator]::CreateInstance($type,$flags,$null,@($Destination,$read,$report),$null)
$type.GetMethod('Recover',$flags).Invoke($updater,$null)
if($type.GetField('Current',$flags).GetValue($updater).ToString() -ne '1.0.35'){throw 'Not v1.0.35'}
$manifest=[IO.File]::ReadAllBytes("$new\Update.txt")
$next=$type.GetMethod('Newer',$flags).Invoke($updater,(,$manifest))
$type.GetMethod('Install',$flags).Invoke($updater,(,$next))
if($script:requests.Count -ne 1 -or $script:requests[0] -ne 'download/v1.0.36/Launcher.zip'){throw 'Expected only the launcher package'}
if((Get-FileHash "$Destination/Engine.exe").Hash -ne (Get-FileHash "$r/../Release135/Fresh/Engine.exe").Hash){throw 'Engine changed'}
foreach($line in Get-Content "$Destination\SHA256SUMS.txt"){
    $sha,$file=$line -split '  ',2
    if((Get-FileHash "$Destination\$file").Hash -ne $sha){throw $file}
}
$type.GetMethod('Recover',$flags).Invoke($updater,$null)
if($type.GetMethod('Newer',$flags).Invoke($updater,(,$manifest)) -or $type.GetField('Current',$flags).GetValue($updater).ToString() -ne '1.0.36'){throw 'Version not saved'}
Write-Output "Launcher and Engine verified $script:requests"













