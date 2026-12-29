#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

if (( EUID == 0 )); then
  SUDO=()
else
  SUDO=(sudo)
fi

if command -v pacman >/dev/null 2>&1; then
  "${SUDO[@]}" pacman -S --needed --noconfirm python tk ffmpeg
  PYTHON_BIN=python
elif command -v apt-get >/dev/null 2>&1; then
  "${SUDO[@]}" apt-get update
  "${SUDO[@]}" apt-get install -y python3 python3-venv python3-tk ffmpeg
  PYTHON_BIN=python3
else
  echo "Desteklenen paket yöneticisi bulunamadı. CachyOS/Arch (pacman) veya Debian/Ubuntu (apt) gerekir." >&2
  exit 1
fi

APP_DIR="$HOME/.local/share/video-indirici"
mkdir -p "$APP_DIR"
install -m 0644 app.py "$APP_DIR/app.py"
"$PYTHON_BIN" -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/python" -m pip install --upgrade pip
"$APP_DIR/.venv/bin/python" -m pip install --upgrade -r "$PWD/requirements.txt"

mkdir -p "$HOME/.local/share/applications" "$HOME/.local/bin"
cat > "$HOME/.local/bin/video-indirici" <<EOF
#!/usr/bin/env bash
cd "$APP_DIR"
exec "$APP_DIR/.venv/bin/python" "$APP_DIR/app.py" "\$@"
EOF
chmod +x "$HOME/.local/bin/video-indirici"
cat > "$HOME/.local/share/applications/video-indirici.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=3qu1n0x3 | Youtube Downloader
Comment=Yetkili olduğunuz videoları indirin
Exec=$HOME/.local/bin/video-indirici
Icon=video-x-generic
Terminal=false
Categories=AudioVideo;Network;
EOF
chmod +x "$HOME/.local/share/applications/video-indirici.desktop"
echo "Kurulum tamamlandı. Uygulamayı menüden '3qu1n0x3 | Youtube Downloader' diye açabilir veya ./run.sh kullanabilirsiniz."
