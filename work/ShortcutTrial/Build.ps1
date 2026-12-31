$ErrorActionPreference='Stop'
$n="$(Split-Path $PSScriptRoot)\BlastersOnline"
$w=Split-Path $n
$src="$w\SingleROM"
$origin="$(Split-Path $w)\Reconstruction\config"
$dst="$PSScriptRoot\Compiled"
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$refs=@('WindowsBase','PresentationCore','PresentationFramework')|ForEach-Object {"/r:$net\WPF\$_.dll"}
$refs+=@("/r:$net\System.Xaml.dll","/r:System.IO.Compression.FileSystem.dll","/r:System.IO.Compression.dll","/r:System.Drawing.dll","/r:System.Web.Extensions.dll","/r:System.Runtime.dll","/r:System.Runtime.WindowsRuntime.dll","/r:C:\Program Files (x86)\Windows Kits\10\UnionMetadata\10.0.26100.0\Windows.winmd")
$files=@("$dst\Kit.cs","$PSScriptRoot\Setup.cs","$src\DiscordPresence.cs","$origin\Framework.cs","$w\Dungeons\InfiniteInferno\Inferno.cs","$dst\Catalog.cs")
$files+=@('Trust','Approved','Updater','Startup')|ForEach-Object {"$src\Updates\$_.cs"}
$files+=@('Filter','Focus','PadArt','Refine')|ForEach-Object {"$src\PadUpdate\$_.cs"}
$files+=@('Bindings','Window','Controls','Display')|ForEach-Object {"$src\FastBuilder\$_.cs"}
$files+=@('Project','Realtime')|ForEach-Object {"$n\$_.cs"}
$files+=@("$dst\Group.cs","$dst\Match.cs")
$refs+="/resource:$PSScriptRoot\Kit\Engine.exe,PC.Game"
if(!(Test-Path "$dst\Group.cs")){
 $key=[byte[]]::new(32)
 [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($key)
 ('internal static class PublicGroup { public const string Seed="'+[Convert]::ToBase64String($key)+'"; }')|Set-Content "$dst\Group.cs"
}
$original="$w\Release110\Kit\Launcher.exe"
if((Get-FileHash $original).Hash -ne '9A9CFBEC085A1BCE5553ABC3084539BB2FC21A83FD0A92BECE1A85E466570E57'){throw 'Expected the original 1.0.10 launcher'}
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes($original))
foreach($id in $asm.GetManifestResourceNames()){
 $inputStream=$asm.GetManifestResourceStream($id)
 $out=[IO.File]::Create("$dst\$id")
 try{$inputStream.CopyTo($out)}finally{$out.Dispose();$inputStream.Dispose()}
 $refs+="/resource:$dst\$id,$id"
}

$body=@('internal static partial class Inferno {','  static Patch[] ForEdition(int n) {','    switch(n) {')
$method=$asm.GetType("Inferno").GetMethod("ForEdition",[Reflection.BindingFlags]'Static,NonPublic')
foreach($idx in 0..4){
 $body+=('      case '+$idx+': return new Patch[] {')
 foreach($item in $method.Invoke($null,@($idx))){
  $values=@{}
  foreach($field in $item.GetType().GetFields([Reflection.BindingFlags]'Instance,NonPublic')){$values[$field.Name]=$field.GetValue($item)}
  if((Get-FileHash "$dst\Inferno.$($values.Resource).gz").Hash -ne $values.CompressedHash){throw 'Resource mismatch'}
  $body+=('        new Patch("{0}","{1}",{2}L,{3}L,{4}L,"{5}","{6}"),' -f $values.FileName,$values.Resource,$values.Offset,$values.SourceBytes,$values.ResultBytes,$values.Digest,$values.CompressedHash)
 }
 $body+='      };'
}
$body+=@('      default: throw new System.ArgumentOutOfRangeException("n");','    }','  }','}')
[IO.File]::WriteAllLines("$dst\Catalog.cs",$body)
$kit=[IO.File]::ReadAllText("$PSScriptRoot\Kit.cs")
$anchor='    Status(100,labels[n]+"  ·  Ready to play");'
if(!$kit.Contains($anchor)){throw 'Invalid kit source'}
$kit=$kit.Replace($anchor,('    Inferno.Ensure(file,n,Status); if(mode!=2)Inferno.SeedMenuHints();'+[Environment]::NewLine+$anchor))
$kit=$kit.Replace('new ProcessStartInfo(Path.Combine(root,"Engine.exe"),"--play "', 'new ProcessStartInfo(Match.Runtime(),"--play "').Replace('using(var engine=Process.Start(start))', 'using(var match=new Match(start,n)) using(var engine=Process.Start(start))')
if(!$kit.Contains('new Match(start,n)') -or !$kit.Contains('Match.Runtime()')){throw 'Wrong launch path'}
[IO.File]::WriteAllText("$dst\Kit.cs",$kit)
& "$net\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$src\Builder.ico" "/out:$dst\Launcher.exe" @refs @files
if($LASTEXITCODE){throw 'Compilation failed'}
Get-Item "$dst\Launcher.exe"|Select-Object FullName,Length


foreach($file in "Launcher.exe","Builder.exe"){Copy-Item "$dst\Launcher.exe" "$PSScriptRoot\Kit\$file" -Force}
