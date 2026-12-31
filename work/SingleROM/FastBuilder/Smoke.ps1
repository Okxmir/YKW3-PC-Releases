param([string]$Folder)
$ErrorActionPreference="Stop"
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$Folder=(Resolve-Path -LiteralPath $Folder).Path
$shell=New-Object -ComObject Shell.Application
$existing=@($shell.Windows()|ForEach-Object {$_.HWND})
function Get-TestWindow($proc){
    for($i=0;$i -lt 50;$i++){
        $proc.Refresh()
        if($proc.HasExited){throw "Exited with code $($proc.ExitCode)"}
        if($proc.MainWindowHandle -ne 0){
            return [System.Windows.Automation.AutomationElement]::FromHandle($proc.MainWindowHandle)
        }
        Start-Sleep -Milliseconds 180
    }
    throw "No window for $($proc.Id)"
}
function Find-Widget($win,[string]$label){
    $cond=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,$label)
    $win.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$cond)
}
$builder=Start-Process "$Folder\Builder.exe" -WorkingDirectory $Folder -PassThru -WindowStyle Hidden
$w=Get-TestWindow $builder
"Window $($w.Current.Name)"
$button=Find-Widget $w "Build game"
if(!$button){throw 'Build button missing'}
$button.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
if(!$builder.WaitForExit(15000)){throw "Builder did not finish"}
Start-Sleep -Milliseconds 1700
$proc=Get-Process Launcher | Where-Object Path -EQ "$Folder\Launcher.exe"
if(!$proc){throw 'Launcher missing'}
$win=Get-TestWindow $proc
"Window $($win.Current.Name)"
if(!(Find-Widget $win 'Play')){throw 'Play button missing'}
$toggle=Find-Widget $win '60 FPS interpolation'
"60 FPS $($toggle.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Current.ToggleState)"
if(!$proc.CloseMainWindow()){throw 'Could not close test launcher'}
$found=$false
foreach($item in $shell.Windows()){
    if($item.Document.Folder.Self.Path -eq $Folder){
        "Explorer $($item.Document.Folder.Self.Path)"
        $found=$true
        if($existing -notcontains $item.HWND){$item.Quit()}
    }
}
if(!$found){throw 'Explorer not detected'}
