#!/usr/bin/env bash
set -euo pipefail
repo=maxlpld/Cantilever-Align
root="$HOME/.local/share/cantilever-align"
if [[ $(id -u) == 0 ]]; then echo 'Run as your desktop user, without sudo.' >&2; exit 1; fi
if command -v apt-get >/dev/null && [[ ${CA_SKIP_APT:-0} != 1 ]]; then
  missing=()
  for pkg in python3 python3-venv usbutils curl ca-certificates libgl1 libegl1 libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 libxcb-keysyms1 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libdbus-1-3 v4l-utils; do
    if [[ $(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true) != "install ok installed" ]]; then missing+=("$pkg"); fi
  done
  if (( ${#missing[@]} )); then
    sudo apt-get update
    sudo apt-get install -y "${missing[@]}"
  fi
fi
python3 -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
if [[ -n ${BASH_SOURCE[0]:-} && -f ${BASH_SOURCE[0]} ]]; then
  src=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
else
  src=$(mktemp -d)
  trap 'rm -rf -- "$src"' EXIT
  curl -fsSL "https://codeload.github.com/$repo/tar.gz/refs/heads/main" | tar xz -C "$src" --strip-components=1
fi
bash "$src/setup.sh"
