param(
    [Parameter(Mandatory=$true)][ValidatePattern('^(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})$')][string]$Version,
    [switch]$RebuildLauncher,
    [switch]$Draft
)
$ErrorActionPreference='Stop'
$repository='Okxmir/YKW3-PC-Releases'
$src=Split-Path $PSScriptRoot -Parent
$python=Join-Path (Split-Path $src -Parent) 'outils\ia\Scripts\python.exe'
$folder="D:\YoKaiWatch3-1080p\Releases\v$Version"
if($RebuildLauncher){& "$src\FastBuilder\Build.ps1"}
if(!(Test-Path -LiteralPath $folder)){
    & $python -X utf8 "$PSScriptRoot\release.py" $Version $folder
    if($LASTEXITCODE){throw 'Packaging failed'}
}
& $python -X utf8 "$PSScriptRoot\verify.py" $Version $folder
if($LASTEXITCODE){throw 'Validation failed. Check the kit or choose an unused version.'}
Write-Output "Verified $folder"
if(!$Draft){return}
# This is the only publishing path. It requires the explicit -Draft switch.
$info=gh repo view $repository --json nameWithOwner,isEmpty,visibility | ConvertFrom-Json
if($LASTEXITCODE -or $info.nameWithOwner -cne $repository -or $info.visibility -ne 'PUBLIC'){throw 'Check GitHub repository'}
if($info.isEmpty){
    # GitHub requires a commit for the release tag. Never run git in the game workspace.
    $temp=Join-Path ([IO.Path]::GetTempPath()) ('YKW3-empty-'+[guid]::NewGuid().ToString('N'))
    if($env:GIT_DIR -or $env:GIT_WORK_TREE -or $env:GIT_INDEX_FILE){throw 'Clear Git directory overrides'}
    git init --quiet -b main $temp
    if($LASTEXITCODE){throw 'Git init failed'}
    git -C $temp -c user.name=Okxmir -c user.email=developer@example.invalid commit --quiet --allow-empty -m 'Initialize releases'
    if($LASTEXITCODE){throw 'Empty commit failed'}
    $files=git -C $temp ls-tree -r --name-only HEAD
    if($LASTEXITCODE -or $files){throw 'Unexpected files in the release tree'}
    git -C $temp -c 'credential.helper=' -c 'credential.helper=!gh auth git-credential' push "https://github.com/$repository.git" HEAD:refs/heads/main
    if($LASTEXITCODE){throw 'Unable to initialize the empty branch'}
}
$assets=@('Update.txt','Launcher.zip','Engine.zip','Tools.zip','YKW3-PC-Builder.zip')|ForEach-Object {Join-Path $folder $_}
gh release create "v$Version" --repo $repository --target main --draft --title "PC Builder v$Version" --notes "New players should download YKW3-PC-Builder.zip. Existing users with automatic updates can open Launcher.exe." @assets
if($LASTEXITCODE){throw 'Draft creation failed. Check existing drafts before retrying.'}
Write-Output "Review the five assets, edit the notes and publish as Latest at https://github.com/$repository/releases"
