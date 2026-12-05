#!/usr/bin/env python3
"""
Benchmark de los perfiles de recon.py en el CardputerZero.

  bench.py HOST [--net CIDR] [--profiles quick,services,...] [--slow] [--repeat N] [--label TXT]

Mide por perfil: tiempo, hosts/puertos/hallazgos, memoria pico de nmap (RSS),
minimo de RAM disponible del sistema, temperatura y throttling.
Guarda JSON y CSV en /opt/recon/bench/. Solo contra redes/hosts en su alcance autorizado.
"""
import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recon  # noqa: E402

OUT = os.path.join(recon.HOME, "bench")
DEFAULT = ["quick", "services", "os", "web", "ssh", "smb", "audit"]
SLOW = ["all", "udp", "vuln"]


def mem_available_mb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return -1


def temp_c():
    try:
        return round(int(open("/sys/class/thermal/thermal_zone0/temp").read()) / 1000.0, 1)
    except (OSError, ValueError):
        return None


def throttled():
    try:
        r = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=3)
        return r.stdout.strip().split("=")[-1] or None
    except (OSError, subprocess.SubprocessError):
        return None


def timed_nmap(args, limit=3600):
    """Ejecuta nmap midiendo tiempo, RSS pico y RAM libre minima. Devuelve dict."""
    out = open(os.path.join("/tmp", "bench_%d.xml" % os.getpid()), "w+b")
    t_start, t0 = temp_c(), time.time()
    mem_min = mem_available_mb()
    p = subprocess.Popen(["nmap", "-oX", "-"] + args, stdout=out, stderr=subprocess.DEVNULL)
    ru, rc = None, None
    while True:
        pid, status, ru = os.wait4(p.pid, os.WNOHANG)
        if pid:
            rc = os.waitstatus_to_exitcode(status)
            break
        m = mem_available_mb()
        if m >= 0:
            mem_min = min(mem_min, m)
        if time.time() - t0 > limit:
            p.kill()
        time.sleep(0.5)
    secs = time.time() - t0
    out.seek(0)
    xml = out.read().decode("utf-8", "replace")
    out.close()
    hosts = recon.parse_xml(xml) if xml.lstrip().startswith("<?xml") else []
    return {
        "secs": round(secs, 1), "rc": rc,
        "rss_mb": round(ru.ru_maxrss / 1024.0, 1) if ru else None,
        "mem_min_mb": mem_min, "temp_start": t_start, "temp_end": temp_c(),
        "hosts": hosts,
    }


def summarize(name, r, findings=None):
    hosts = r.pop("hosts")
    row = {"perfil": name, "seg": r["secs"], "hosts": len(hosts),
           "puertos": sum(len(h["ports"]) for h in hosts),
           "hallazgos": len(findings if findings is not None else recon.analyze(hosts)),
           "rss_mb": r["rss_mb"], "ram_libre_min_mb": r["mem_min_mb"],
           "temp_ini": r["temp_start"], "temp_fin": r["temp_end"], "rc": r["rc"]}
    return row, hosts


def print_table(rows):
    cols = ["perfil", "seg", "hosts", "puertos", "hallazgos", "rss_mb", "ram_libre_min_mb",
            "temp_ini", "temp_fin"]
    heads = ["perfil", "seg", "hosts", "ptos", "hall", "RSS", "RAMmin", "T0", "T1"]
    w = [max(len(h), *(len(str(r.get(c))) for r in rows)) for c, h in zip(cols, heads)]
    print("  ".join(h.ljust(x) for h, x in zip(heads, w)))
    print("  ".join("-" * x for x in w))
    for r in rows:
        print("  ".join(str(r.get(c)).ljust(x) for c, x in zip(cols, w)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("--net", help="CIDR para medir 'escanear mi red' (descubrir + top100)")
    ap.add_argument("--profiles", help="lista separada por comas (por defecto: %s)" % ",".join(DEFAULT))
    ap.add_argument("--slow", action="store_true", help="incluye all, udp y vuln (pueden tardar mucho)")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--label", default="", help="nota libre, p.ej. 'wifi, TUI cerrada'")
    a = ap.parse_args()

    for tgt in [a.host] + ([a.net] if a.net else []):
        if not recon.in_scope(tgt):
            sys.exit("%s no esta en el alcance autorizado. Agreguelo con:\n"
                     "  python3 %s scope add %s" % (tgt, os.path.join(recon.HOME, "recon.py"), tgt))

    profs = a.profiles.split(",") if a.profiles else DEFAULT + (SLOW if a.slow else [])
    bad = [p for p in profs if p not in recon.PROFILES]
    if bad:
        sys.exit("Perfiles desconocidos: %s" % ", ".join(bad))

    print("// BENCH host=%s net=%s repeat=%d label=%s" % (a.host, a.net, a.repeat, a.label))
    print("// RAM libre inicial: %s MB  temp: %s C  throttled: %s" %
          (mem_available_mb(), temp_c(), throttled()))
    rows = []
    for rep in range(1, a.repeat + 1):
        if a.net:  # equivalente a "Escanear mi red"
            print("> red 1/2 discover %s" % a.net)
            r = timed_nmap(["-sn", "-T4", a.net])
            row, hosts = summarize("red:discover", r, [])
            row["rep"] = rep
            rows.append(row)
            mine = recon.local_ips()
            live = [h["ip"] for h in hosts if h["ip"] not in mine][:32]
            if live:
                print("> red 2/2 quick sobre %d hosts" % len(live))
                r = timed_nmap(list(recon.PROFILES["quick"]) + live)
                row, _ = summarize("red:quick(%d)" % len(live), r)
                row["rep"] = rep
                rows.append(row)
        for p in profs:
            print("> %s %s" % (p, a.host))
            r = timed_nmap(list(recon.PROFILES[p]) + [a.host])
            row, _ = summarize(p, r)
            row["rep"] = rep
            rows.append(row)

    print()
    print_table(rows)
    print("\n// RAM libre final: %s MB  temp: %s C  throttled: %s" %
          (mem_available_mb(), temp_c(), throttled()))

    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(OUT, "bench_" + dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    meta = {"when": dt.datetime.now().isoformat(timespec="seconds"), "host": a.host, "net": a.net,
            "label": a.label, "throttled": throttled(), "rows": rows}
    json.dump(meta, open(base + ".json", "w"), indent=2)
    with open(base + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("// guardado:", base + ".{json,csv}")


if __name__ == "__main__":
    main()
