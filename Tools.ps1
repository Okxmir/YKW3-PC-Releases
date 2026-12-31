# Optional. Requires Cargo with the Rust 2024 edition.
param([string]$Build="$PSScriptRoot\build")
$ErrorActionPreference='Stop'
$root="$PSScriptRoot\work\sources\clockwork"
& cargo build --release --locked --manifest-path "$root\Cargo.toml" --target-dir "$Build\cargo"
if($LASTEXITCODE){throw 'Rust build failed'}
New-Item -ItemType Directory -Force "$Build\tools"|Out-Null
foreach($tool in 'ctrx','recomp'){Copy-Item "$Build\cargo\release\$tool.exe" "$Build\tools" -Force}
