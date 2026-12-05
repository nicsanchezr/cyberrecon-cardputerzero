#!/usr/bin/env python3
"""Build cybervaras-recon_<version>_arm64.deb  (no root needed; needs dpkg-deb).

  python3 build_deb.py            -> dist/cybervaras-recon_1.0.0_arm64.deb
"""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(os.path.join(ROOT, "app-builder.json")))
PKG, VER = meta["package_name"], meta["version"]
MAINT = "Nicolas Sanchez (nicsanchezr) <nicsanchezr@users.noreply.github.com>"
HOMEPAGE = meta["store"]["source_repo"]
stage = os.path.join(ROOT, "dist", "stage")
deb = os.path.join(ROOT, "dist", "%s_%s_arm64.deb" % (PKG, VER))


def put(src, dst, mode):
    d = os.path.join(stage, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, src), d)
    os.chmod(d, mode)


shutil.rmtree(stage, ignore_errors=True)
for f in ("recon.py", "tui.py", "i18n.py", "gfx.py"):
    put("src/" + f, "usr/lib/%s/%s" % (PKG, f), 0o644)
for f in ("JetBrainsMono-Regular.ttf", "JetBrainsMono-Bold.ttf", "OFL-JetBrainsMono.txt"):
    put("assets/fonts/" + f, "usr/lib/%s/fonts/%s" % (PKG, f), 0o644)
put("packaging/cybervaras-recon.sh", "usr/bin/%s" % PKG, 0o755)
put("packaging/cybervaras-recon.desktop", "usr/share/APPLaunch/applications/%s.desktop" % PKG, 0o644)
put("packaging/cybervaras-recon.png", "usr/share/APPLaunch/share/images/%s.png" % PKG, 0o644)
put("LICENSE", "usr/share/doc/%s/copyright" % PKG, 0o644)
put("README.md", "usr/share/doc/%s/README.md" % PKG, 0o644)
put("packaging/postinst", "DEBIAN/postinst", 0o755)
# empty placeholder: postinst fills it with a capability-enabled copy of nmap
ph = os.path.join(stage, "usr/lib/%s/nmap-cap" % PKG)
open(ph, "w").close()
os.chmod(ph, 0o755)

size_kb = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(stage) for f in fs) // 1024
with open(os.path.join(stage, "DEBIAN", "control"), "w") as f:
    f.write("Package: %s\nVersion: %s\nArchitecture: arm64\nMaintainer: %s\n"
            "Section: net\nPriority: optional\nInstalled-Size: %d\n"
            "Depends: python3 (>= 3.9), python3-pil, nmap, iproute2, libcap2-bin\n"
            "Homepage: %s\n"
            "Description: CyberVaras Recon - nmap network recon and quick audit (ES/EN)\n"
            " Network discovery, port/service scans and a simple findings engine on the\n"
            " CardputerZero LCD. Educational and defensive use only: scan only networks\n"
            " you own or are authorized to test.\n"
            % (PKG, VER, MAINT, size_kb, HOMEPAGE))
os.makedirs(os.path.dirname(deb), exist_ok=True)
subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "-b", stage, deb], check=True)
shutil.rmtree(stage)
print("OK", deb, os.path.getsize(deb), "bytes")
