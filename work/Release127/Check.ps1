param([string]$Path=$PSScriptRoot)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Path\Launcher.exe"))
$kit=$asm.GetType('Kit')
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$kit.GetField('root',$flags).SetValue($null,$Path)
$kit.GetField('store',$flags).SetValue($null,"$Path\Data")
$app=[Windows.Application]::new()
$profile=[Activator]::CreateInstance($asm.GetType('YW3PC.Profil'))
$form=[Activator]::CreateInstance($asm.GetType('YW3PC.Fenetre'),@($profile,$true))
$obj=$form.Content
$f=[Reflection.BindingFlags]'Instance,NonPublic'
try{
foreach($lang in 'en-US','fr-FR'){
 [Threading.Thread]::CurrentThread.CurrentCulture=[Globalization.CultureInfo]::GetCultureInfo($lang)
 foreach($i in 0,1,2){
  $form.GetType().GetMethod('Choose',$f).Invoke($form,@([int]$i))
  $obj.Measure([Windows.Size]::new(1920,1080))
  $obj.Arrange([Windows.Rect]::new(0,0,$obj.DesiredSize.Width,$obj.DesiredSize.Height))
  $obj.UpdateLayout()
  $label=$form.GetType().GetField('space',$f).GetValue($form)
  $hint=$form.GetType().GetField('workspaceHint',$f).GetValue($form)
  $expected=@('38[.,]7 GB','14[.,]4 GB','No HD pack')[$i]
  Write-Output "$lang $i $($label.Text)"
  if($label.Text -notmatch $expected -or $label.Text -notmatch 'GB free' -or $label.Text -match 'GiB' -or $hint.ToolTip -notlike "*$(@(65,40,3)[$i]) GiB*"){throw 'Wrong label'}
  foreach($text in $label,$hint){
   $meas=[Windows.Controls.TextBlock]::new()
   $meas.FontFamily=$text.FontFamily;$meas.FontSize=$text.FontSize;$meas.FontWeight=$text.FontWeight;$meas.Text=$text.Text
   $meas.Measure([Windows.Size]::new(3000,500))
   if($meas.DesiredSize.Width -gt $text.ActualWidth -or $meas.DesiredSize.Height -gt $text.ActualHeight){throw "Text clipped $($text.Text)"}
  }
  if($lang -eq 'fr-FR'){
   $out=[Windows.Media.Imaging.RenderTargetBitmap]::new([int]$obj.ActualWidth,[int]$obj.ActualHeight,96,96,[Windows.Media.PixelFormats]::Pbgra32)
   $out.Render($obj)
   $enc=[Windows.Media.Imaging.PngBitmapEncoder]::new()
   $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($out))
   $file=[IO.File]::Create("$PSScriptRoot\mode$i.png")
   try{$enc.Save($file)}finally{$file.Dispose()}
  }
 }
}
}finally{$form.Close()}
