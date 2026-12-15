#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root="$HOME/.local/share/cantilever-align"
conf="$HOME/.config/cantilever-align"
apps="$HOME/.local/share/applications"
bin="$HOME/.local/bin"
version=$(cat VERSION)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
mkdir -p "$root/versions" "$apps" "$bin" "$conf"
dest=$(mktemp -d "$root/versions/$version.XXXXXXXX")
trap 'rm -rf -- "$dest"' ERR
echo "Preparing Cantilever Align $version"
cp -r Assembly *.py VERSION icon.svg eo-setup.sh requirements.txt config.yaml README.md "$dest/"
python3 -m venv "$dest/.venv"
"$dest/.venv/bin/python" -m pip install --disable-pip-version-check -q -r "$dest/requirements.txt"
echo 'Testing new version'
QT_QPA_PLATFORM=offscreen "$dest/.venv/bin/python" "$dest/test_workflow.py"
if [[ ! -e "$conf/config.yaml" ]]; then
  sed 's|^inventory: .*|inventory: ~/.local/share/cantilever-align/inventory|' config.yaml > "$conf/config.yaml"
fi
cat > "$bin/cantilever-align.tmp" <<'LAUNCH'
#!/usr/bin/env bash
set -eu
root="$HOME/.local/share/cantilever-align"
app=$(readlink -f "$root/current")
exec "$app/.venv/bin/python" "$app/main.py" --config "$HOME/.config/cantilever-align/config.yaml" "$@"
LAUNCH
chmod 755 "$bin/cantilever-align.tmp"
mv "$bin/cantilever-align.tmp" "$bin/cantilever-align"
cat > "$apps/cantilever-align.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Cantilever Align
Comment=Align an AFM carrier and document chip attachment
Exec="$bin/cantilever-align"
Icon=$root/current/icon.svg
Terminal=false
Categories=Science;Education;
StartupWMClass=cantilever-align
Actions=Demo;

[Desktop Action Demo]
Name=Open demonstration
Exec="$bin/cantilever-align" --demo
DESKTOP
if [[ -L "$root/current" ]]; then
  ln -sfn "$(readlink -f "$root/current")" "$root/previous"
fi
ln -s "$dest" "$root/activate-$$"
mv -Tf "$root/activate-$$" "$root/current"
trap - ERR
if command -v update-desktop-database >/dev/null; then update-desktop-database "$apps" || true; fi
echo "Installed $version. Open Cantilever Align from the applications menu."
