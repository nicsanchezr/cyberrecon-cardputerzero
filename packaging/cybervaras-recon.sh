#!/bin/sh
# CyberVaras Recon launcher. Runs as the normal user (never root). Network scans use a
# private copy of nmap with file capabilities, created by the package's postinst.
# Importing tui (instead of running it as a script) lets Python use the precompiled .pyc.
exec /usr/bin/python3 -I -c 'import sys; sys.path.insert(0, "/usr/lib/cybervaras-recon"); import tui; tui.entry()'
