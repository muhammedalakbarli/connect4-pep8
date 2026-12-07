#!/usr/bin/env bash
# Add the game to the Linux application menu (for the current user).
set -e
root="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"
cat > "$apps/connectfour.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Connect Four
Comment=Play against the computer or a friend
Comment[az]=Dördü bir xəttə düz: kompüterə və ya dosta qarşı
Exec="$root/play.sh"
Icon=$root/packaging/icon.png
Terminal=false
Categories=Game;BoardGame;
DESKTOP
echo "Installed $apps/connectfour.desktop"
