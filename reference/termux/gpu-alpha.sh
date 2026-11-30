#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
case "${1:-}" in
  apply|rollback) action=$1 ;;
  *) echo 'usage: bash ~/gpu-alpha.sh apply|rollback' >&2; exit 64 ;;
esac
source "$HOME/debian-shell.sh"
safe_path "$ROOTFS"
bundle=/opt/pad7spro-gpu-release-test/releases/r3.6-argb1
if root "pgrep -f '$X11_SERVER_RE' >/dev/null"; then
  die 'Save your work, then run bash ~/debian-stop.sh in Termux before switching'
fi
mount_all
root "chroot '$ROOTFS' /usr/bin/env PATH=/usr/local/bin:/usr/bin:/bin /usr/bin/python3 '$bundle/switch-alpha-release.py' '$action' '$bundle'"
