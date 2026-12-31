param([string]$Trial,[string]$Release,[string]$OldEngine)
$ErrorActionPreference="Stop"
$src=Split-Path $PSScriptRoot -Parent
$base=Split-Path (Split-Path $src -Parent) -Parent
if(Test-Path $Trial){throw 'Use a new empty directory'}
$Trial=[IO.Path]::GetFullPath($Trial)
$Release=(Resolve-Path $Release).Path
$mock="$Trial\Source\work\SingleROM"
New-Item -ItemType Directory -Path "$mock\Updates","$Trial\Source\Reconstruction" | Out-Null
foreach($dir in 'FastBuilder','PadUpdate'){
    New-Item -ItemType Directory "$mock\$dir"|Out-Null
    Copy-Item "$src\$dir\*.cs" "$mock\$dir"
}
Copy-Item "$src\FastBuilder\Build.ps1" "$mock\FastBuilder"
Copy-Item -Path "$src\Kit.cs","$src\Setup.cs","$src\DiscordPresence.cs","$src\Builder.ico" -Destination $mock
Copy-Item -Path "$src\Updates\*.cs" -Destination "$mock\Updates"
Copy-Item -Path "$base\Reconstruction\config" -Destination "$Trial\Source\Reconstruction" -Recurse
# Only substitute transport and baseline version in a separate test binary.
$path="$mock\Updates\Updater.cs"
$stub='File.AppendAllText(Path.Combine(Kit.root,"requests.txt"),path+"\n");
using(var input=File.OpenRead(Path.Combine(Kit.root,"Server",Path.GetFileName(path))))return Read(input,limit);
}
static byte[] NotUsed(string path,int limit){'
$text=[IO.File]::ReadAllText($path).Replace('Current=new Version(1,0,0)','Current=new Version(0,9,0)').Replace('var request=(HttpWebRequest)',$stub+'var request=(HttpWebRequest)')
if(!$text.Contains('requests.txt')){throw 'Missing fixture'}
[IO.File]::WriteAllText($path,$text)
& "$mock\FastBuilder\Build.ps1" -Destination $mock
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Assert-Kit([string]$dir){
    foreach($line in Get-Content "$dir\SHA256SUMS.txt"){
        $hash,$file=$line -split '  ',2
        if((Get-FileHash -LiteralPath "$dir\$file").Hash -ne $hash){throw "Mismatched $file"}
    }
}
foreach($case in 'Launcher','Engine','Current','Invalid','Corrupt','Locked','Recovery','GitHub'){
    $dir="$Trial\$case"
    [IO.Compression.ZipFile]::ExtractToDirectory("$Release\YKW3-PC-Builder.zip",$dir)
    Assert-Kit $dir
    $protected=foreach($file in 'Data\games\Save.dat','Data\settings.ini','Assets\Langues\fr\test.yhd','Data\modules\test.dll','Runtime\test.txt'){
        $item=New-Item -ItemType File -Path "$dir\$file" -Force
        [IO.File]::WriteAllText($item.FullName,'keep')
        @{file=$item.FullName;mtime=(Get-Item $item.FullName).LastWriteTimeUtc}
    }
    if($case -ne 'GitHub'){
        New-Item -ItemType Directory "$dir\Server"|Out-Null
        Copy-Item "$Release\*.zip","$Release\Update.txt" "$dir\Server"
        Copy-Item "$mock\Launcher.exe","$mock\Builder.exe" $dir -Force
        if($case -ne 'Current'){Move-Item "$dir\Update.txt" "$dir\baseline.txt"}
    }
    if($case -in @('Engine','Locked')){
        Copy-Item $OldEngine "$dir\Engine.exe" -Force
        if((Get-FileHash "$dir\Engine.exe").Hash -eq (Get-FileHash "$src\Kit\Engine.exe").Hash){throw 'Need distinct old engine'}
    }
    if($case -eq 'Invalid'){[IO.File]::AppendAllText("$dir\Server\Update.txt","x")}
    if($case -eq 'Corrupt'){
        $bin=[IO.File]::ReadAllBytes("$dir\Server\Launcher.zip");$bin[22]=$bin[22] -bxor 1
        [IO.File]::WriteAllBytes("$dir\Server\Launcher.zip",$bin)
    }
    if($case -eq 'Recovery'){
        $id=[guid]::NewGuid().ToString('N')
        $backup="$dir\.Updates\$id"
        New-Item -ItemType Directory $backup | Out-Null
        [IO.File]::WriteAllText("$dir\.Updates\Pending.txt",$id)
        Copy-Item "$Release\Update.txt" "$backup\signed"
        Copy-Item "$dir\Engine.exe" "$backup\old-Engine.exe"
        Copy-Item $OldEngine "$dir\Engine.exe" -Force
        New-Item -ItemType File "$dir\Data\Offline.txt"|Out-Null
    }
    $block=$null
    if($case -eq 'Locked'){$block=[IO.File]::Open("$dir\Engine.exe",'Open','Read','Read')}
    $exe="$dir\Launcher.exe"
    $stamp=(Get-Item "$dir\Engine.exe").LastWriteTimeUtc
    $first=Start-Process $exe -WorkingDirectory $dir -WindowStyle Hidden -PassThru
    try{
        $found=$null
        for($i=0;$i -lt 100;$i++){
            Start-Sleep -Milliseconds 180
            $found=Get-Process -Name Launcher -ErrorAction SilentlyContinue|Where-Object {$_.Path -eq $exe -and $_.MainWindowTitle -like '*PC Builder*v*'}|Select-Object -First 1
            if($found){break}
        }
        if(!$found){throw "No UI $case"}
        $title=$found.MainWindowTitle
        if(!$found.CloseMainWindow() -or !$found.WaitForExit(6000)){throw "Window close failed $case"}
        $first.Refresh()
        if($first.ExitCode -ne 0){throw "Nonzero exit $case"}
    }finally{if($block){$block.Dispose()}}
    if(Test-Path "$dir\.Updates\Pending.txt"){throw "Unresolved transaction $case"}
    foreach($entry in $protected){
        if((Get-Item $entry.file).LastWriteTimeUtc -ne $entry.mtime -or [IO.File]::ReadAllText($entry.file) -cne 'keep'){throw "Modified user file $case"}
    }
    $requests=if(Test-Path "$dir\requests.txt"){(Get-Content "$dir\requests.txt") -join ' '}else{''}
    if($case -in @('Launcher','Engine','GitHub')){
        Assert-Kit $dir
        if($title -notmatch 'v1\.0\.0'){throw "Wrong title $case"}
    }elseif((Get-FileHash $exe).Hash -ne (Get-FileHash "$mock\Launcher.exe").Hash -or (Get-FileHash "$dir\Builder.exe").Hash -ne (Get-FileHash "$mock\Builder.exe").Hash){throw "Rollback $case"}
    if($case -eq 'Launcher' -and (Get-Item "$dir\Engine.exe").LastWriteTimeUtc -ne $stamp){throw 'Engine rewritten'}
    if($case -eq 'Recovery' -and (Get-FileHash "$dir\Engine.exe").Hash -ne (Get-FileHash "$src\Kit\Engine.exe").Hash){throw 'Recovery failed'}
    if($case -eq 'Locked' -and (Get-FileHash "$dir\Engine.exe").Hash -ne (Get-FileHash $OldEngine).Hash){throw 'Locked engine modified'}
    $expected=if($case -in @('GitHub','Recovery')){''}else{'latest/download/Update.txt'}
    if($case -in @('Launcher','Engine','Corrupt','Locked')){$expected+=' download/v1.0.0/Launcher.zip'}
    if($case -in @('Engine','Locked')){$expected+=' download/v1.0.0/Engine.zip'}
    if($requests -cne $expected){throw "Wrong downloads $case $requests"}
    "$case OK - $title - $requests"
}
