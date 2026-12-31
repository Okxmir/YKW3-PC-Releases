$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$root="$PSScriptRoot\Maint\"
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$root\Builder.exe"))
$kit=$asm.GetType('Kit')
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$kit.GetField('root',$flags).SetValue($null,$root)
$kit.GetField('store',$flags).SetValue($null,"$root\Data")
if(!$kit.GetMethod('CanCompact',$flags).Invoke($null,$null)){throw 'Missing compact option'}
$kit.GetMethod('CompactHD',$flags).Invoke($null,$null)
$app=[Windows.Application]::new()
$profile=[Activator]::CreateInstance($asm.GetType('YW3PC.Profil'))
$form=[Activator]::CreateInstance($asm.GetType('YW3PC.Fenetre'),@($profile,$true))
$obj=$form.Content
$obj.Measure([Windows.Size]::new(1920,1080))
$obj.Arrange([Windows.Rect]::new(0,0,$obj.DesiredSize.Width,$obj.DesiredSize.Height))
$obj.UpdateLayout()
$out=[Windows.Media.Imaging.RenderTargetBitmap]::new([int]$obj.ActualWidth,[int]$obj.ActualHeight,96,96,[Windows.Media.PixelFormats]::Pbgra32)
$out.Render($obj)
$enc=[Windows.Media.Imaging.PngBitmapEncoder]::new()
$enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($out))
$file=[IO.File]::Create("$PSScriptRoot\builder.png")
$enc.Save($file)
$file.Dispose()
$form.Close()
Get-Content "$root\Data\Build.log" -Tail 4
