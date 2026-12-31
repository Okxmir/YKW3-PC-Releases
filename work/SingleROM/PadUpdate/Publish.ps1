$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$stage=Join-Path $PSScriptRoot 'Stage'
$save=Join-Path $PSScriptRoot 'Saved'
$pack='D:\YoKaiWatch3-1080p\Packs'
$live=Join-Path $root 'YoKaiWatch3'
$report=Get-Content "$stage/Report.json" -Raw |ConvertFrom-Json
$lines=Get-Content "$stage/Packs.txt"
function Install-PadVersion([string]$from,[string]$to,[string]$expected,[string]$backup){
  $old=(Get-FileHash -LiteralPath $to).Hash
  $new=(Get-FileHash -LiteralPath $from).Hash
  if($old -eq $new){return}
  if($old -ne $expected){throw "File changed before update $to"}
  $parent=Split-Path -Parent $backup
  New-Item -ItemType Directory -Force -Path $parent |Out-Null
  if(!(Test-Path -LiteralPath $backup)){Copy-Item -LiteralPath $to -Destination $backup}
  if((Get-FileHash -LiteralPath $backup).Hash -ne $old){throw "Backup mismatch $backup"}
  $tmp=$to+'.'+[guid]::NewGuid().ToString("N")+'.new'
  Copy-Item -LiteralPath $from -Destination $tmp
  if((Get-FileHash -LiteralPath $tmp).Hash -ne $new){throw "Copy mismatch $tmp"}
  $swap=$backup+'.replace'
  if([IO.Path]::GetPathRoot($swap) -ne [IO.Path]::GetPathRoot($to)){$swap=Join-Path $pack ("Versions\PadBackup-"+[guid]::NewGuid().ToString("N")+'.yhp')}
  [IO.File]::Replace($tmp,$to,$swap)
  if((Get-FileHash -LiteralPath $to).Hash -ne $new){throw "Install mismatch $to"}
}
foreach($lg in 'en','fr','it','de','es'){
 $file=Join-Path $stage "$lg/Enseignes.yhp"
 $expected=$report.$lg
 if((Get-FileHash $file).Hash -ne $expected.sha256){throw "Source changed $lg"}
 Install-PadVersion $file "$pack/$lg/Enseignes.yhp" $expected.previous "$save/Packs/$lg/Enseignes.yhp"
 Install-PadVersion $file "$root/work/langues/separes/Langues/$lg/Enseignes.yhp" $expected.previous "$save/Build/$lg/Enseignes.yhp"
 $local="$live/HD/Langues/$lg"
 if(Test-Path "$local/Enseignes.yhp"){
    $prior="$local/installe.txt"
    $receiptHash=(Get-FileHash $prior).Hash
    $oldLines=Get-Content -LiteralPath $prior
    Install-PadVersion $file "$local/Enseignes.yhp" $expected.previous "$save/Game/$lg/Enseignes.yhp"
    $receipt=""
    foreach($line in $lines){
       $info=$line.Split([char]9)
       if($info[0] -ne $lg){continue}
       $path=Join-Path $local $info[1]
       $f=Get-Item -LiteralPath $path
       if($f.Length -ne [long]$info[2]){throw "Unexpected file size $path"}
       $value=$info[3]+' '+$f.LastWriteTimeUtc.Ticks+' '+$info[1]
       if($info[1] -ne 'Enseignes.yhp' -and $oldLines -notcontains $value){
           if((Get-FileHash -LiteralPath $path).Hash -ne $info[3]){throw "Unverified file $path"}
       }
       $receipt+=$value+[char]10
    }
    [IO.File]::WriteAllText("$stage/$lg/installe.txt",$receipt,[Text.UTF8Encoding]::new($false))
    Install-PadVersion "$stage/$lg/installe.txt" $prior $receiptHash "$save/Game/$lg/installe.txt"
    Write-Output "Installed $lg"
 }
 Write-Output "Verified $lg $($expected.changed) icons"
}
Install-PadVersion "$stage/Packs.txt" "$pack/Catalogue-HD.txt" (Get-FileHash "$save/Packs.txt").Hash "$save/Catalogue-HD.txt"
Install-PadVersion "$stage/Configurer.exe" "$live/Configurer.exe" (Get-FileHash "$save/Local-Configurer.exe").Hash "$save/Local-Configurer.exe"
Write-Output 'Local launcher and catalog updated'
