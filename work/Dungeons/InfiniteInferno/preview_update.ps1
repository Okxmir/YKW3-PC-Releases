param([Parameter(Mandatory)][string]$Trial,[Parameter(Mandatory)][string]$Resources,
      [Parameter(Mandatory)][string]$Engine,[Parameter(Mandatory)][string]$Progress)
$ErrorActionPreference='Stop'
. "$PSScriptRoot\profiles.ps1"
$parent=Join-Path $VerifyRoot 'Dungeons'
if($Trial -notmatch '^Limbes-Update-[0-9]+$'){throw 'Choose a new trial name'}
$homeDir=Join-Path $parent $Trial
if(Test-Path -LiteralPath $homeDir){throw 'Use a fresh trial'}
$lab="$homeDir\Lab"
$src="$GameRoot\work\SingleROM"
$kit="$lab\Source\work\SingleROM"
$private="$lab\Source\work\Dungeons\InfiniteInferno"
$config="$lab\Source\Reconstruction\config"
$old="$lab\Before"
$new="$lab\After"
$feed="$lab\Packages"
$py="$GameRoot\work\outils\ia\Scripts\python.exe"
foreach($dir in @("$kit\Updates","$kit\FastBuilder","$kit\PadUpdate",$private,$config,$old)){
    New-Item -ItemType Directory -Path $dir |Out-Null
}
foreach($sub in 'Updates','FastBuilder','PadUpdate'){Copy-Item "$src\$sub\*.cs" "$kit\$sub"}
Copy-Item "$src\FastBuilder\Build.ps1" "$kit\FastBuilder"
Copy-Item "$src\Kit.cs","$src\Setup.cs","$src\DiscordPresence.cs","$src\Builder.ico" $kit
Copy-Item "$GameRoot\Reconstruction\config\Framework.cs","$GameRoot\Reconstruction\config\Style.xaml" $config
Copy-Item "$PSScriptRoot\Build-Private.ps1","$PSScriptRoot\Inferno.cs" $private
# Both binaries trust only this rehearsal. No production key or network involved.
$rsa=[Security.Cryptography.RSA]::Create(3072)
try{
    $public=$rsa.ToXmlString($false)
    [IO.File]::WriteAllText("$kit\Updates\Trust.cs",'internal static class Trust { internal const string RSA = "'+$public+'"; }')
    $path="$kit\Updates\Updater.cs"
    $code=[IO.File]::ReadAllText($path)
    $start=$code.IndexOf('        var request=(HttpWebRequest)')
    $end=$code.IndexOf('    static byte[] Read(Stream')
    if($start -lt 0 -or $end -lt $start){throw 'Missing download function'}
    $transport=@'
        if(path!="latest/download/Update.txt" && path!="download/v1.0.7/Launcher.zip"
           && path!="download/v1.0.7/Engine.zip" && path!="download/v1.0.7/Tools.zip")
            throw new InvalidDataException("Unknown preview file.");
        File.AppendAllText(Path.Combine(Kit.store,"Preview.log"),path+Environment.NewLine);
        using(var input=File.OpenRead(Path.Combine(Kit.root,"Preview",Path.GetFileName(path))))
            return Read(input,limit);
    }

'@
    [IO.File]::WriteAllText($path,$code.Substring(0,$start)+$transport+$code.Substring($end))
    $path="$kit\Updates\Startup.cs"
    $code=[IO.File]::ReadAllText($path).Replace('suffix="   ·   v"','suffix="   ·   Local test   ·   v"')
    [IO.File]::WriteAllText($path,$code)
    & "$kit\FastBuilder\Build.ps1" -Destination $old
    & "$private\Build-Private.ps1" -Resources $Resources -Destination $new
    & "$PSScriptRoot\stage.ps1" -Destination "$homeDir\Player" -Build $old -Lang fr -Progress $Progress
    & $py -B -X utf8 "$PSScriptRoot\preview_feed.py" "$src\Updates" "$homeDir\Player" $new $Engine $feed
    if($LASTEXITCODE){throw 'Package verification failed'}
    foreach($version in '1.0.6','1.0.7'){
        $folder="$feed\v$version"
        $bytes=[IO.File]::ReadAllBytes("$folder\manifest.body")
        $sig=$rsa.SignData($bytes,[Security.Cryptography.HashAlgorithmName]::SHA256,[Security.Cryptography.RSASignaturePadding]::Pkcs1)
        $raw=[Convert]::ToBase64String($sig)+[char]10+[Text.Encoding]::ASCII.GetString($bytes)
        [IO.File]::WriteAllText("$folder\Update.txt",$raw,[Text.Encoding]::ASCII)
    }
}finally{$rsa.Dispose()}
& "$PSScriptRoot\stage.ps1" -Destination "$lab\Validation" -Build $old -Lang fr -Progress $Progress
foreach($dir in "$lab\Validation","$homeDir\Player"){
    New-Item -ItemType Directory "$dir\Preview" |Out-Null
    Copy-Item "$feed\v1.0.7\*.zip","$feed\v1.0.7\Update.txt" "$dir\Preview"
    Copy-Item "$feed\v1.0.6\Update.txt" $dir
    $list=@(Get-Content "$feed\v1.0.6\manifest.body"|Select-Object -Skip 4|ForEach-Object {
        $fields=$_.Split(' ')
        if((Get-FileHash -LiteralPath "$dir\$($fields[2])").Hash -ne $fields[1]){throw 'Wrong initial file'}
        $fields[1]+'  '+$fields[2]
    })
    $list+=(Get-FileHash "$dir\Update.txt").Hash.ToLowerInvariant()+'  Update.txt'
    [IO.File]::WriteAllText("$dir\SHA256SUMS.txt",($list -join [char]10)+[char]10,[Text.Encoding]::ASCII)
    Rename-Item -LiteralPath "$dir\Data\Offline.txt" -NewName 'LocalPreview.txt'
    if(Test-Path "$dir\Data\mods"){throw 'Expected a player without the extension'}
}
