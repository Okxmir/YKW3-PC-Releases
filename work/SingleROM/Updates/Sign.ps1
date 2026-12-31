param([string]$Manifest,[switch]$Initialize)
$ErrorActionPreference='Stop'
# The private key stays in the releasing Windows user's CSP store.
$params=New-Object System.Security.Cryptography.CspParameters(24)
$params.KeyContainerName='YKW3-Local-Fork-Signing'
$public=Join-Path $PSScriptRoot 'Trust.cs'
if(!$Initialize){
    $params.Flags=[System.Security.Cryptography.CspProviderFlags]::UseExistingKey
}elseif(Test-Path -LiteralPath $public){throw 'The trust anchor already exists.'}
$key=[System.Security.Cryptography.RSACryptoServiceProvider]::new(3072,$params)
try{
    $key.PersistKeyInCsp=$true
    if($key.KeySize -lt 3072){throw 'Signing key too small'}
    $line='internal static class Trust { internal const string RSA = "'+$key.ToXmlString($false)+'"; }'
    if($Initialize){
        [IO.File]::WriteAllText($public,$line+[Environment]::NewLine,[Text.Encoding]::ASCII)
        return
    }
    if([IO.File]::ReadAllText($public).Trim() -cne $line){throw 'The signing key does not match Trust.cs'}
    $bytes=[IO.File]::ReadAllBytes($Manifest)
    $signature=$key.SignData($bytes,'SHA256')
    if(!$key.VerifyData($bytes,'SHA256',$signature)){throw 'Invalid signature'}
    [Convert]::ToBase64String($signature)
}finally{$key.Dispose()}
