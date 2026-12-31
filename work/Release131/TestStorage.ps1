param([string]$Path=$PSScriptRoot)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$Path\Launcher.exe"))
$kit=$asm.GetType('Kit')
$flags=[Reflection.BindingFlags]'Static,NonPublic'
$kit.GetField('store',$flags).SetValue($null,"$PSScriptRoot\Data")
$app=[Windows.Application]::new()
$f=[Reflection.BindingFlags]'Instance,NonPublic'
function Save-View($obj,$filename){
 $obj.Measure([Windows.Size]::new(1920,1080))
 $obj.Arrange([Windows.Rect]::new(0,0,$obj.DesiredSize.Width,$obj.DesiredSize.Height))
 $obj.UpdateLayout()
 if(!$filename){return}
 $out=[Windows.Media.Imaging.RenderTargetBitmap]::new([int]$obj.ActualWidth,[int]$obj.ActualHeight,96,96,[Windows.Media.PixelFormats]::Pbgra32)
 $out.Render($obj)
 $enc=[Windows.Media.Imaging.PngBitmapEncoder]::new()
 $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($out))
 $file=[IO.File]::Create("$PSScriptRoot\$filename.png")
 try{$enc.Save($file)}finally{$file.Dispose()}
}
$catalog=Get-Content "$PSScriptRoot\catalog.json" -Raw|ConvertFrom-Json
foreach($lang in 'en-US','fr-FR'){
 [Threading.Thread]::CurrentThread.CurrentCulture=[Globalization.CultureInfo]::GetCultureInfo($lang)
 foreach($case in @('empty','fr','de')){
 $root=@{empty=$Path;fr='D:\YoKaiWatch3-1080p\Test-HUD-HD';de="$PSScriptRoot\..\Release128"}[$case]
 $kit.GetField('root',$flags).SetValue($null,$root)
 $profile=[Activator]::CreateInstance($asm.GetType('YW3PC.Profil'))
 $form=[Activator]::CreateInstance($asm.GetType('YW3PC.Fenetre'),@($profile,$true))
 try{
 if($case -ne 'empty'){
  $rom=if($case -eq 'fr'){'France'}else{'Germany'}
  $form.GetType().GetMethod('SelectRom',$f).Invoke($form,@("$PSScriptRoot\..\..\Yo-Kai Watch 3 ($rom).3ds"))
  if($form.GetType().GetField('lang',$f).GetValue($form) -ne @{fr=1;de=2}[$case]){throw 'Wrong language'}
 }
 foreach($i in 0,1,2){
  $form.GetType().GetMethod('Choose',$f).Invoke($form,@([int]$i))
  $file=if($lang -eq 'fr-FR'){"$case-$i"}else{''}
  Save-View $form.Content $file
  $label=$form.GetType().GetField('space',$f).GetValue($form)
  $hint=$form.GetType().GetField('workspaceHint',$f).GetValue($form)
  $expected=@{empty=@('38[.,]7','14[.,]4');fr=@('41[.,]1','16[.,]8');de=@('41[.,]4','16[.,]8')}
  if($lang -eq 'fr-FR'){"$case $i $($label.Text) / $($hint.Text)"}
  if($label.Text -notmatch 'GB free' -or $hint.ToolTip -match '65 GiB|65 GB' -or $label.Text -match 'GiB'){throw 'Unit mismatch'}
  if($i -eq 2){
   if($label.Text -notmatch 'Original graphics' -or $hint.Text -notmatch 'No HD pack'){throw 'Original'}
  }else{
   if($label.Text -notmatch $expected[$case][$i]){throw 'Wrong total'}
   $bytes=0L
   foreach($entry in $catalog.psobject.Properties){
    if($entry.Name -notmatch "^(Common/|Languages/$case/)" -or ($i -eq 1 -and $entry.Name -notmatch 'yhd$|yhp$')){continue}
    $name=Join-Path $root "Assets/$($entry.Name)"
    if(Test-Path -LiteralPath $name){$bytes+=(Get-Item -LiteralPath $name).Length}
   }
   $arg=@{empty=-1;fr=1;de=2}[$case]
   $snapshot=[Activator]::CreateInstance($asm.GetType('YW3PC.PackSpace'),$f,$null,@($arg,$i),$null)
   if($snapshot.GetType().GetField('Installed',$f).GetValue($snapshot) -ne $bytes){throw 'Wrong disk measurement'}
   $full=$case -eq 'de' -or ($case -eq 'fr' -and $i -eq 1)
   if(($label.Text -match 'on disk') -ne $full){throw 'Wrong actual vs estimate'}
  }
  foreach($text in $label,$hint){
   $meas=[Windows.Controls.TextBlock]::new()
   $meas.FontFamily=$text.FontFamily;$meas.FontSize=$text.FontSize;$meas.FontWeight=$text.FontWeight;$meas.Text=$text.Text
   $meas.Measure([Windows.Size]::new(3000,500))
   if($meas.DesiredSize.Width -gt $text.ActualWidth -or $meas.DesiredSize.Height -gt $text.ActualHeight){throw "Text clipped $($text.Text)"}
  }
 }
 }finally{$form.Close()}
 }
}
"18 storage states passed"
