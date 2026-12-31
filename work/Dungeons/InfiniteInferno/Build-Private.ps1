param(
 [Parameter(Mandatory=$true)][string]$Resources,
 [Parameter(Mandatory=$true)][string]$Destination,
 [string]$WarmUI
)
# Isolated compilation. The original Launcher sources and public kit are read-only.
$ErrorActionPreference='Stop'
$root=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$src="$root\work\SingleROM"
$origin="$root\Reconstruction\config"
if(Test-Path -LiteralPath $Destination){throw "Use a fresh build directory."}
$dst=(New-Item -ItemType Directory -Path $Destination).FullName
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$refs=@('WindowsBase','PresentationCore','PresentationFramework')|ForEach-Object {"/r:$net\WPF\$_.dll"}
$refs+=@("/r:$net\System.Xaml.dll","/r:System.IO.Compression.FileSystem.dll","/r:System.IO.Compression.dll","/r:System.Drawing.dll","/r:System.Web.Extensions.dll")
$files=@("$dst\Kit.cs","$src\Setup.cs","$src\DiscordPresence.cs","$origin\Framework.cs","$PSScriptRoot\Inferno.cs","$dst\Catalog.cs")
$files+=@('Trust','Approved','Updater','Startup')|ForEach-Object {"$src\Updates\$_.cs"}
$files+=@('Filter','Focus','PadArt','Refine')|ForEach-Object {"$src\PadUpdate\$_.cs"}
$files+=@('Bindings','Window','Controls','Display')|ForEach-Object {"$src\FastBuilder\$_.cs"}
$utf8=[Text.UTF8Encoding]::new($false)
$kit=[IO.File]::ReadAllText("$src\Kit.cs")
$anchor='    Status(100,labels[n]+"  ·  Ready to play");'
if([regex]::Matches($kit,[regex]::Escape($anchor)).Count -ne 1){throw "Cannot locate the end of the preparation step."}
$newKit=$kit.Replace($anchor,('    Inferno.Ensure(file,n,Status);'+[Environment]::NewLine+$anchor))
if($WarmUI){
 $ids=@(Get-Content -LiteralPath $WarmUI)
 if($ids.Count -lt 1 -or $ids.Count -gt 64 -or @($ids|Where-Object {$_ -cnotmatch '^[a-f0-9]{1,16}$'}).Count){throw "Invalid menu texture IDs"}
 [IO.File]::WriteAllLines("$dst\WarmUI.txt",$ids,[Text.Encoding]::ASCII)
 $refs+="/resource:$dst\WarmUI.txt,MenuTextureHints"
 $newKit=$newKit.Replace($anchor,('    if(mode!=2)Inferno.SeedMenuHints();'+[Environment]::NewLine+$anchor))
}
[IO.File]::WriteAllText("$dst\Kit.cs",$newKit,$utf8)
$body=@('internal static partial class Inferno {','  static Patch[] ForEdition(int n) {','    switch(n) {')
$idx=0
$commonDigest=''
foreach($lang in @('en','fr','de','it','es')){
 $report=Get-Content -LiteralPath (Join-Path $Resources "$lang.json") -Raw -Encoding utf8 | ConvertFrom-Json
 if($report.language -cne $lang -or $report.stages.Count -ne 8 -or $report.dialogue_rows -ne 217){throw "Incomplete proof for $lang"}
 $body+=('      case '+$idx+': return new Patch[] {')
 foreach($item in @('common',$lang)){
  $common=$item -eq 'common'
  $meta=if($common){$report.shared_patch}else{$report.language_patch}
  $name=if($common){'yw_a.fa'}else{"yw_lg_$lang.fa"}
  $gz=(Get-Item -LiteralPath (Join-Path $Resources "$item.gz")).FullName
  if(($meta.hash -cnotmatch '^[0-9a-f]{64}$') -or ((Get-FileHash -LiteralPath $gz).Hash -ne $meta.sha256)){throw "Mismatched $item patch"}
  if($common){
   if($commonDigest -and $commonDigest -cne $meta.hash){throw 'Expected shared game archives'}
   $commonDigest=$meta.hash
  }
  if(!$common -or $idx -eq 0){$refs+="/resource:$gz,Inferno.$item.gz"}
  $body+=('        new Patch("{0}","{1}",{2}L,{3}L,{4}L,"{5}","{6}"),' -f $name,$item,$meta.offset,$meta.source_size,$meta.size,$meta.hash,$meta.sha256)
 }
 $body+='      };'
 ++$idx
}
$body+=@('      default: throw new System.ArgumentOutOfRangeException("n");','    }','  }','}')
[IO.File]::WriteAllLines("$dst\Catalog.cs",$body,$utf8)
& "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\Builder.ico" "/resource:$origin\Style.xaml,Style.xaml" "/out:$dst\Launcher.exe" @refs @files
if($LASTEXITCODE){throw 'Private launcher compilation failed'}
Copy-Item -LiteralPath "$dst\Launcher.exe" -Destination "$dst\Builder.exe"
Get-Item "$dst\Launcher.exe","$dst\Builder.exe" |Select-Object FullName,Length
