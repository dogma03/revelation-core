#!/bin/sh
# Install a local set directly from the core checkout, without a GUI.
set -eu
root=$(dirname "$(realpath "$0")")
exec python3 -IB "$root/standalone.py" "$@"
