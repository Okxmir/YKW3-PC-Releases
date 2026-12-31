param([string]$target)
$ErrorActionPreference='Stop'
if(!$target){throw "Missing target"}
$bin=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$target\Launcher.exe"))
$flags=[Reflection.BindingFlags]'Static,NonPublic,Public'
$stream=$bin.GetManifestResourceStream('PC.Game')
$digest=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($stream)).Replace('-','')
$stream.Dispose()
if($digest -ne (Get-FileHash -LiteralPath "$target\Engine.exe").Hash){throw 'Mismatch'}
"Embedded PC.Game OK $digest"
$bin.GetType('Kit').GetField('root',$flags).SetValue($null,$target)
$chosen=$bin.GetType('Match').GetMethod('Runtime',$flags).Invoke($null,@())
if($chosen -ne "$target\Engine.exe"){throw $chosen}
"OK launcher selected $chosen"
