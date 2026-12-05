#!/bin/sh
# CyberVaras Recon launcher. Runs as the normal user (never root). Network scans use a
# private copy of nmap with file capabilities, created by the package's postinst.
# Python bytecode is cached per user in ~/.cache (first launch compiles, next ones are fast).
PYC="${XDG_CACHE_HOME:-$HOME/.cache}/cybervaras-recon/pyc"
exec /usr/bin/python3 -I -X pycache_prefix="$PYC" -c 'import sys; sys.path.insert(0, "/usr/lib/cybervaras-recon"); import tui; tui.entry()'
