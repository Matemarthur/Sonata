#!/usr/bin/env bash
# Instala Sonata en CachyOS / Arch: dependencias del sistema (mpv, ffmpeg) y un venv con el resto.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Instalando mpv (incluye libmpv) y ffmpeg…"
sudo pacman -S --needed --noconfirm mpv ffmpeg python

echo "==> Creando entorno virtual en $DIR/.venv…"
python -m venv "$DIR/.venv"
"$DIR/.venv/bin/pip" install --upgrade pip
"$DIR/.venv/bin/pip" install -r "$DIR/requirements.txt"

echo "==> Creando acceso directo en el menú de aplicaciones…"
mkdir -p "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps"
cp "$DIR/assets/sonata.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/sonata-player.svg"
cat > "$HOME/.local/share/applications/sonata.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Sonata
GenericName=Reproductor de música
Comment=Reproductor de música local con biblioteca, ecualizador y visualizador
Exec=$DIR/sonata.sh
Icon=$DIR/assets/sonata.svg
Terminal=false
Categories=AudioVideo;Audio;Player;Music;
StartupWMClass=sonata
DESKTOP
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo
echo "Listo. Abre 'Sonata' desde el menú o ejecuta: $DIR/sonata.sh"
