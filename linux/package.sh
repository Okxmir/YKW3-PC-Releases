#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
dest=$(mktemp -d "$PWD/out/AppDir.XXXXXX")
mkdir -p "$dest/tools" "$dest/lib"
dotnet restore linux -r linux-x64 --locked-mode
dotnet publish linux -c Release -r linux-x64 --no-restore --self-contained true -o "$dest"
cp out/cargo/release/{ctrx,recomp} "$dest/tools/"
cp out/engine/Engine "$dest/"
cp -r work/Release136/Fresh/Licenses "$dest/"
python3 linux/stage.py "$dest"
export LD_LIBRARY_PATH="$HOME/.local/sdl3/lib:${LD_LIBRARY_PATH:-}"
for binary in "$dest/Engine" "$dest/Builder/libykw3codec.so" "$dest/tools/"*; do
    ldd "$binary" | awk '/lib(SDL3|spng|turbojpeg|archive|zstd|curl|jpeg|lz4|brotli|nghttp2|psl|ssh|nettle|hogweed|gnutls|unistring|idn2|xml2|ldap|lber|icu|rhash|b2|lzma|bz2|acl|expat|gmp|tasn1|p11-kit|sasl2|gcc_s|stdc\+\+).* => \// {print $1, $3}' |
      while read -r name src; do cp -L "$src" "$dest/lib/$name"; done
done
# Keep the host environment for GCC, Python, the file picker and the graphics driver.
cat > "$dest/AppRun" <<'EOF'
#!/bin/sh
dir=$(dirname "$(readlink -f "$0")")
exec "$dir/Launcher" "$@"
EOF
chmod +x "$dest/AppRun"
patchelf --set-rpath '$ORIGIN/lib' "$dest/Engine"
cat > "$dest/ykw3.desktop" <<'EOF'
[Desktop Entry]
Name=Yo-kai Watch 3 Linux
Exec=AppRun
Icon=ykw3
Type=Application
Categories=Game;
Terminal=false
EOF
convert 'work/SingleROM/Builder.ico[0]' -resize 256x256 "$dest/ykw3.png"
cp "$dest/ykw3.png" "$dest/.DirIcon"
curl -fsSL --retry 3 https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage -o out/appimagetool
echo 'e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03  out/appimagetool' | sha256sum -c
chmod +x out/appimagetool
chmod -R a+rX "$dest"
curl -fsSL --retry 3 https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o out/runtime
echo '617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  out/runtime' | sha256sum -c
ARCH=x86_64 out/appimagetool --appimage-extract-and-run --runtime-file out/runtime "$dest" out/YKW3-Linux-Builder-x86_64.AppImage
unset LD_LIBRARY_PATH
export XDG_DATA_HOME="$PWD/out/Linux test data"
image=out/YKW3-Linux-Builder-x86_64.AppImage
"$image" --appimage-extract-and-run --self-test
# Test profile discovery from the actual AppImage directory, even with no server access.
testdir=$(mktemp -d)
ln "$image" "$testdir/preview.AppImage"
python3 - "$testdir" <<'PY'
import sys,json,base64,secrets,pathlib
cfg=dict(Host='a'*20+'.supabase.co',Key='sb_publishable_'+'x'*32,Seed=base64.b64encode(secrets.token_bytes(32)).decode())
(pathlib.Path(sys.argv[1])/'YKW3-Online.json').write_text(json.dumps(cfg))
PY
"$testdir/preview.AppImage" --appimage-extract-and-run --self-test | grep 'Online profile, shared port and private channel cleanup OK'
timeout 75 xvfb-run -a "$image" --appimage-extract-and-run --preview "$PWD/out/screens"
test -s out/screens/Display.png
sha256sum "$image"
"$dest/Engine" --help
bash linux/module_test.sh "$dest"
if [[ "${HD_TEST:-0}" == 1 ]]; then
    python3 -m venv out/hd-check
    out/hd-check/bin/pip install --only-binary=:all: 'numpy>=2,<3' 'Pillow>=11,<14' 'zstandard>=0.23,<1'
    out/hd-check/bin/pip install --only-binary=:all: 'torch>=2.7,<3' --index-url https://download.pytorch.org/whl/cpu
    out/hd-check/bin/python -I -B linux/hd_test.py "$dest"
fi
