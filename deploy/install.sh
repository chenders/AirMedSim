#!/usr/bin/env bash
# Reviewed local helper installation only. Does not initialize state or activate units.
set -euo pipefail
[[ ${1:-} == --confirm && $# == 1 ]] || { echo 'BLOCKED: install.sh --confirm required' >&2; exit 1; }
[[ $EUID == 0 && $(uname -s) == Linux ]] || { echo 'BLOCKED: root on Linux required' >&2; exit 1; }
source_dir=$(dirname "$(readlink -f "$0")")
[[ ! -L /opt/airmedsim && ! -L /opt/airmedsim/tools ]] || { echo 'BLOCKED: symlink install root' >&2; exit 1; }
[[ ! -e /opt/airmedsim/tools ]] || { echo 'BLOCKED: tools already installed; reviewed replacement required' >&2; exit 1; }
install -d -o root -g root -m 0755 /opt/airmedsim /opt/airmedsim/tools
install -o root -g root -m 0644 "$source_dir/deployment.py" /opt/airmedsim/tools/
install -o root -g root -m 0755 "$source_dir/airmedsim-deploy" "$source_dir/airmedsim-backup" /opt/airmedsim/tools/
for unit in "$source_dir"/systemd/*; do
    target=/etc/systemd/system/$(basename "$unit")
    [[ ! -e $target && ! -L $target ]] || { echo "BLOCKED: existing unit $target" >&2; exit 1; }
    install -o root -g root -m 0644 "$unit" "$target"
done
systemctl daemon-reload
echo 'Installed definitions only. Review config/state and apply before enabling units.'
