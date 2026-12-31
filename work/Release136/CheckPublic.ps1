param([string]$Destination)
$ErrorActionPreference='Stop'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$release='C:\Y3src\work/Release136/Final'
$assembly=[Reflection.Assembly]::Load([IO.File]::ReadAllBytes('C:\Y3src\work/Release135\Fresh\Launcher.exe'))
$type=$assembly.GetType('Updater')
$get=$type.GetMethod('Download',[Reflection.BindingFlags]'Static,NonPublic')
New-Item -ItemType Directory -Path $Destination|Out-Null
foreach($name in 'Update.txt','Engine.zip','Launcher.zip','Tools.zip','YKW3-PC-Builder.zip'){
    $local=Get-Item "$release\$name"
    $limit=if($name -eq 'Update.txt'){65536}else{[int]$local.Length}
    $path=if($name -in @('Update.txt','YKW3-PC-Builder.zip')){"latest/download/$name"}else{"download/v1.0.36/$name"}
    $data=$get.Invoke($null,@($path,$limit))
    [IO.File]::WriteAllBytes("$Destination\$name",$data)
    if((Get-FileHash "$Destination\$name").Hash -ne (Get-FileHash $local.FullName).Hash){throw $name}
    if($name -eq 'Update.txt'){
        $rt=$type.GetNestedType('Release',[Reflection.BindingFlags]'NonPublic')
        $r=[Activator]::CreateInstance($rt,[Reflection.BindingFlags]'Instance,NonPublic',$null,(,$data),$null)
        $v=$rt.GetField('Version',[Reflection.BindingFlags]'Instance,NonPublic').GetValue($r)
        if($v.ToString() -ne '1.0.36'){throw 'Manifest version mismatch'}
        "Launcher accepted signature v$v"
    }
    "Verified $path $($data.Length)"
}










