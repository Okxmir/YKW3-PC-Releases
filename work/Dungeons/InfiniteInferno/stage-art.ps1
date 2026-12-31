param(
 [Parameter(Mandatory=$true)][string]$Destination,
 [Parameter(Mandatory=$true)][ValidateSet("en","de","it","es")][string]$Lang
)
# Private lab profiles use the stock Builder with an existing HD cache.
$ErrorActionPreference='Stop'
. "$PSScriptRoot\profiles.ps1"
$dir=(Resolve-Path -LiteralPath $Destination).Path
$safe=(Resolve-Path -LiteralPath "$VerifyRoot\Dungeons").Path.TrimEnd('\')+'\'
if(!$dir.StartsWith($safe,[StringComparison]::OrdinalIgnoreCase) -or !(Test-Path -LiteralPath "$dir\Data\Offline.txt")){throw 'Expected an offline dungeon test profile'}
$py="$GameRoot\work\outils\ia\Scripts\python.exe"
$work="$dir\Data\Artwork"
$art=Join-Path $work $Lang
$base="$VerifyRoot\YKW3-1.0.6-Advanced\Data\Artwork\fr"
$previous=$env:Y3_WORK
try {
 $env:Y3_WORK=$work
 @'
from pathlib import Path
import sys
root=Path(sys.argv[1])
sys.path.insert(0,str(root/'Builder'))
from launcher import create
create(root,root/'Data'/'Artwork',root/'Assets',sys.argv[2])
'@ | & $py -B -X utf8 - $dir $Lang
 if($LASTEXITCODE){throw 'Could not extract launcher assets from the HD cache'}
} finally {$env:Y3_WORK=$previous}
# These four icons come from the identical, language-independent base archive.
foreach($n in 0..3) {
 $name="Tab$n.png"
 if(!(Test-Path -LiteralPath "$art\$name")){Copy-Item -LiteralPath "$base\$name" -Destination "$art\$name"}
 if((Get-FileHash -LiteralPath "$base\$name").Hash -ne (Get-FileHash -LiteralPath "$art\$name").Hash){throw "Different common art $name"}
}
foreach($name in 'Title.png','Town.jpg','Friends.png') {
 if((Get-Item -LiteralPath "$art\$name").Length -lt 1024){throw "Invalid artwork $name"}
}
"Ready $Lang"
