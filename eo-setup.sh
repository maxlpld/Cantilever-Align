#!/usr/bin/env bash
set -euo pipefail
page='https://www.ids-imaging.com/go/edmund/'
url='https://en.ids-imaging.com/tl_files/downloads/ids-software-suite/software/edmund/49610_Linux_all.tgz'
case "${1:-}" in
  --download)
    dest="${2:-$PWD/49610_Linux_all.tgz}"
    tmp=$(mktemp)
    trap 'rm -f -- "$tmp"' EXIT
    curl -fL --retry 2 --connect-timeout 15 --max-time 900 "$url" -o "$tmp"
    tar -tzf "$tmp" >/dev/null
    mv -- "$tmp" "$dest"
    echo "Vendor package saved at $dest. Follow the included IDS installation instructions."
    ;;
  *)
    echo "EO USB/GigE Linux driver and instructions: $page"
    echo 'Install the native driver for your CPU and OS using the instructions in the vendor archive.'
    if command -v lsusb >/dev/null; then lsusb; fi
    if command -v ldconfig >/dev/null; then ldconfig -p | awk '/libueye_api/'; fi
    launcher="$HOME/.local/bin/cantilever-align"
    if [[ -x $launcher ]]; then "$launcher" --camera-check; fi
    ;;
esac
