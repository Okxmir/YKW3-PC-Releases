param([Parameter(Mandatory=$true)][string]$Launcher,[Parameter(Mandatory=$true)][string]$Test)
# Run the actual installed method in an isolated store without opening any saves.
$ErrorActionPreference='Stop'
if($Test -notmatch '^[A-Za-z0-9_-]+$'){throw 'Invalid test name'}
$dir="$PSScriptRoot\Trials\$Test"
if(Test-Path -LiteralPath $dir){throw 'Use a new private test folder'}
$dir=(New-Item -ItemType Directory -Path $dir).FullName
$assembly=[Reflection.Assembly]::LoadFile((Resolve-Path -LiteralPath $Launcher).Path)
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$storage=$assembly.GetType("Kit",$true).GetField("store",$flags)
$run=$assembly.GetType("Inferno",$true).GetMethod("Ensure",$flags)
if(!$storage -or !$run){throw 'Missing installer'}
$bad=Join-Path $dir 'truncated.3ds'
[IO.File]::WriteAllText($bad,'non-cartridge data')
function Assert-InfernoRejected([string]$path,[string]$message){
 $storage.SetValue($null,$path)
 $rejected=$false
 try {
  $null=$run.Invoke($null,[object[]]@([string]$bad,1,[Action[int,string]]{param($stage,$label)}))
 }catch{
  $reason=$_.Exception.GetBaseException().Message
  if(!$reason.Contains($message)){throw}
  $rejected=$true;Write-Output $reason
 }
 if(!$rejected){throw 'Accepted invalid input'}
}
$mod="mods\00040000001d6900"
$target=New-Item -ItemType Directory "$dir\Existing\$mod\romfs"
$existing="$target\yw_a.fa"
[IO.File]::WriteAllText($existing,'Existing custom mod')
$old=(Get-FileHash -LiteralPath $existing).Hash
Assert-InfernoRejected "$dir\Existing" 'existing mod'
if((Get-FileHash -LiteralPath $existing).Hash -ne $old -or (Test-Path "$target\yw_lg_fr.fa")){throw 'Changed an unrelated mod'}
Assert-InfernoRejected "$dir\Truncated" 'verification'
if((Test-Path "$dir\Truncated\$mod\romfs") -or (Test-Path "$dir\Truncated\$mod\InfiniteInferno.txt")){throw 'Activated partial update'}
Write-Output 'OK. Both failures left the live paths intact.'
