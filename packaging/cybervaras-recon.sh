#!/bin/sh
# CyberVaras Recon launcher. Runs as the normal user (never root). Network scans use a
# private copy of nmap with file capabilities, created by the package's postinst.
exec /usr/bin/python3 -I /usr/lib/cybervaras-recon/tui.py
