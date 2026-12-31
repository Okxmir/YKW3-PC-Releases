param([string]$Path=$PSScriptRoot)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Path\Launcher.exe"))
$kit=$asm.GetType('Kit')
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$kit.GetField('store',$flags).SetValue($null,"$PSScriptRoot\Data")
$app=[Windows.Application]::new()
$f=[Reflection.BindingFlags]'Instance,NonPublic'
foreach($case in @('empty','fr','de')){
 $root=@{empty=$Path;fr='D:\YoKaiWatch3-1080p\Test-HUD-HD';de="$PSScriptRoot\..\Release128"}[$case]
 $kit.GetField('root',$flags).SetValue($null,$root)
 $profile=[Activator]::CreateInstance($asm.GetType('YW3PC.Profil'))
 $profile.Selection=@{empty=0;fr=1;de=2}[$case]
 $profile.Mode=if($case -eq 'de'){0}else{1}
 $profile.Cartouche="$Path\Game.3ds"
 $form=[Activator]::CreateInstance($asm.GetType('YW3PC.Fenetre'),@($profile))
 try{
 $form.GetType().GetMethod('Montrer',$f).Invoke($form,@(4))
 $obj=$form.Content
 $obj.Measure([Windows.Size]::new(1920,1080))
 $obj.Arrange([Windows.Rect]::new(0,0,$obj.DesiredSize.Width,$obj.DesiredSize.Height))
 $obj.UpdateLayout()
 $out=[Windows.Media.Imaging.RenderTargetBitmap]::new([int]$obj.ActualWidth,[int]$obj.ActualHeight,96,96,[Windows.Media.PixelFormats]::Pbgra32)
 $out.Render($obj)
 $enc=[Windows.Media.Imaging.PngBitmapEncoder]::new()
 $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($out))
 $file=[IO.File]::Create("$PSScriptRoot\game-$case.png")
 try{$enc.Save($file)}finally{$file.Dispose()}
 }finally{$form.Close()}
}
