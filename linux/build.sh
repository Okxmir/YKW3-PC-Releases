#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash linux/engine.sh
bash linux/codec.sh
cargo build --locked --release --manifest-path work/sources/clockwork/Cargo.toml --target-dir out/cargo
bash linux/package.sh
