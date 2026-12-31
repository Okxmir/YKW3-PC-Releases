$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$asm=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes("$PSScriptRoot/Launcher.exe"))
$sf=[Reflection.BindingFlags]'Static,NonPublic,Public'
$k=$asm.GetType('Kit')
$k.GetField('root',$sf).SetValue($null,"$PSScriptRoot\Preview")
$k.GetField('store',$sf).SetValue($null,"$PSScriptRoot\Preview\Data")
foreach($compat in $true,$false){
  $psi=[Diagnostics.ProcessStartInfo]::new()
  $psi.UseShellExecute=$false
  $psi.EnvironmentVariables['YKW3_SAFE_START']='1'
  $k.GetMethod('StartOptions',$sf).Invoke($null,@($psi.psobject.BaseObject,$compat))
  if(($psi.EnvironmentVariables['YKW3_SAFE_START'] -eq '1') -ne $compat){throw 'Wrong launch flag'}
  Write-Output "Compatibility $compat OK"
}
$app=New-Object Windows.Application
foreach($i in 1,0,2,3,4,5){
  $p=[Activator]::CreateInstance($asm.GetType('YW3PC.Profil'))
  $p.Selection=$i%5
  $p.Mode=$i%3
  $p.Draft=($i -eq 5)
  $f=[Activator]::CreateInstance($asm.GetType('YW3PC.Fenetre'),@($p.psobject.BaseObject))
  $root=$f.Content.Child
  $size=New-Object Windows.Size(1040,620)
  $root.Measure($size);$root.Arrange((New-Object Windows.Rect($size)));$root.UpdateLayout()
  $left=$root.Children[0]
  $hint=@($left.Children | Where-Object {$_ -is [Windows.Controls.Border] -and [Windows.Controls.Canvas]::GetTop($_) -eq 548})
  if($hint.Count -ne [int](!$p.Draft)){throw "Hint count $i"}
  if(!$p.Draft){
   $panel=$hint[0].Child
   if($panel.ActualWidth -gt 368 -or $panel.ActualHeight -gt 29 -or $panel.Children[1].Child.Text -ne 'Ctrl'){throw 'layout'}
   "Profile $i hint fits, size $($panel.ActualWidth) x $($panel.ActualHeight)"
  }
  if($i -le 1){
    $img=New-Object Windows.Media.Imaging.RenderTargetBitmap(1040,620,96,96,[Windows.Media.PixelFormats]::Pbgra32)
    $img.Render($root)
    $png=New-Object Windows.Media.Imaging.PngBitmapEncoder
    $png.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($img))
    $out=[IO.File]::Create("$PSScriptRoot\Preview\launcher$i.png")
    try{$png.Save($out)}finally{$out.Dispose()}
  }
}

