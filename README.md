# CV-Recon

**EN** · [ES](#español)

Network recon and quick security audit for the **M5Stack CardputerZero**: scan your network, see what is exposed and what to fix first, all on the device's own 320×170 screen. No laptop, no typing nmap flags.

<p>
<img src="screenshots/01-menu.png" width="320" alt="Menu">
<img src="screenshots/02-scan-network.png" width="320" alt="Scan in progress">
<img src="screenshots/03-results.png" width="320" alt="Hosts ranked by risk">
<img src="screenshots/04-finding.png" width="320" alt="Finding detail">
</p>

> **Educational and defensive use only.** Scan only networks you own or are explicitly authorized to test. The app keeps a scope list and asks for confirmation before scanning any new network.

## Why not just run nmap?

CV-Recon uses nmap as its engine, so the scanning is nmap's. What it adds is everything around it, so the result is readable on a tiny screen and usable in one minute:

- **One-click defaults.** *Scan my network* finds the connected network (WiFi or USB-Ethernet), discovers live hosts, then scans their top 100 ports. No flags, no CIDR to type. Every scan profile ships with timeouts and retry limits, so a scan cannot hang the device.
- **Results you can read at a glance.** Hosts are ranked by risk and tagged with colored severity chips (`C` critical, `A` high, `M` medium, `B` low), instead of a wall of port lines.
- **Findings in plain language.** Telnet, FTP, SMB, VNC, RDP, exposed databases, weak SSH algorithms, obsolete TLS, expired or self-signed certificates, missing HTTP headers and NSE `VULNERABLE` results become short findings that say what is wrong and what to do about it.
- **Live progress.** Progress bar, time left and hosts found, from nmap's own stats.
- **Memory of what you scanned.** Previous hosts are one menu away (*Known hosts*), and every scan is saved as a report (Markdown + JSON).
- **A guard rail.** Authorized-network list; a new network needs your explicit confirmation first.
- **Spanish and English**, switchable from the menu.

## Light on purpose

Measured on a CardputerZero (Debian 13, 352 MB RAM, nmap running):

| | |
|---|---|
| Memory used by the app | about **25 MB** |
| CPU used by the interface during a scan | about **6–8 %** (nmap does the work) |
| Package size | about **190 KB** (the font included) |
| Background service | **none**: it only runs while open |
| Privileges | **normal user, never root** |

No framework: it draws its own screen (Pillow) straight to the LCD and redraws only when something changes. Python, Pillow and nmap are the only dependencies.

## Scans

From the main menu: **Scan my network**, **Scan host**, **Audit host**, **Reports**, **Scope**, **Discover another network** and **Settings**.

For a chosen host: quick, services (`-sV`), audit (NSE scripts), specific ports, OS detection, web, SSH, SMB, common UDP, all ports and NSE vulnerability scripts.

## Install

```
sudo apt install ./cybervaras-recon_1.3.6_arm64.deb
```

Open **CV-Recon** from the APPLaunch menu.

Keys: `F`/`X` (or arrows) move, `C`/Enter accepts, `Z` goes back, `F1` shows help. The labels on the bottom row sit above keys `4`–`8` under the screen.

## CLI

The engine also works from a terminal:

```
python3 /usr/lib/cybervaras-recon/recon.py info
python3 /usr/lib/cybervaras-recon/recon.py host 192.168.1.10 --profile audit
python3 /usr/lib/cybervaras-recon/recon.py report --lang en
```

`CYBERRECON_UI=curses` forces the text interface (for example over SSH).

## Permissions

`network` only. For SYN scans, OS detection and ARP discovery without root, the package makes in `postinst` a private copy of nmap (`/usr/lib/cybervaras-recon/nmap-cap`) with file capabilities `cap_net_raw,cap_net_admin,cap_net_bind_service`, and calls it with `--privileged`. If that is not possible, the app falls back to plain nmap in limited mode and says so on screen. After upgrading the system `nmap` package, run `sudo apt install --reinstall cybervaras-recon` to refresh the copy.

Reports and settings live in `~/.config/CyberVarasRecon/`. Errors, if any, go to `error.log` there.

## Build

```
python3 build_deb.py        # needs dpkg-deb; writes dist/cybervaras-recon_<version>_arm64.deb
```

Developer tools in `tools/`: `fbshot.py` (screenshot of the LCD), `gfxbench.py` (rendering benchmark), `mockup.py` and `make_icon.py`.

## License

MIT, see `LICENSE`. Bundled font: JetBrains Mono, SIL Open Font License 1.1 (`assets/fonts/OFL-JetBrainsMono.txt`). Scanning by [nmap](https://nmap.org).

---

## Español

Reconocimiento de red y auditoría rápida para el **M5Stack CardputerZero**: escanea tu red, ve qué está expuesto y qué corregir primero, todo en la pantalla del propio equipo (320×170). Sin notebook y sin escribir opciones de nmap.

> **Uso educativo y defensivo.** Escanea solo redes propias o con autorización explícita. La app mantiene una lista de alcance y pide confirmación antes de escanear una red nueva.

### ¿Por qué no usar nmap directamente?

CV-Recon usa nmap como motor, así que el escaneo es de nmap. Lo que agrega es todo lo que lo rodea, para que el resultado se lea en una pantalla diminuta y sirva en un minuto:

- **Valores por defecto de un toque.** *Escanear mi red* detecta la red conectada (WiFi o USB-Ethernet), descubre los equipos activos y escanea sus 100 puertos más comunes. Sin opciones ni CIDR que escribir. Cada perfil de escaneo trae límites de tiempo y reintentos, así que un escaneo no puede dejar colgado el equipo.
- **Resultados que se leen de un vistazo.** Los equipos se ordenan por riesgo y llevan insignias de color por severidad (`C` crítica, `A` alta, `M` media, `B` baja), en vez de un listado de puertos.
- **Hallazgos en lenguaje claro.** Telnet, FTP, SMB, VNC, RDP, bases de datos expuestas, algoritmos SSH débiles, TLS obsoleto, certificados vencidos o autofirmados, cabeceras HTTP ausentes y resultados NSE `VULNERABLE` se convierten en hallazgos breves que dicen qué está mal y qué hacer.
- **Progreso en vivo.** Barra de avance, tiempo restante y equipos encontrados, a partir de las estadísticas del propio nmap.
- **Memoria de lo escaneado.** Los equipos anteriores quedan a un menú de distancia (*Equipos conocidos*), y cada escaneo se guarda como informe (Markdown + JSON).
- **Una barrera de seguridad.** Lista de redes autorizadas; una red nueva exige tu confirmación explícita.
- **Español e inglés**, cambiables desde el menú.

### Liviana a propósito

Medido en un CardputerZero (Debian 13, 352 MB de RAM, con nmap corriendo):

| | |
|---|---|
| Memoria usada por la app | unos **25 MB** |
| CPU de la interfaz durante un escaneo | unos **6–8 %** (el trabajo lo hace nmap) |
| Tamaño del paquete | unos **190 KB** (con la fuente incluida) |
| Servicio en segundo plano | **ninguno**: solo corre mientras está abierta |
| Privilegios | **usuario normal, nunca root** |

Sin frameworks: dibuja su propia pantalla (Pillow) directo al LCD y redibuja solo cuando algo cambia. Python, Pillow y nmap son las únicas dependencias.

### Escaneos

Desde el menú principal: **Escanear mi red**, **Escanear equipo**, **Auditar equipo**, **Reportes**, **Alcance**, **Descubrir otra red** y **Ajustes**.

Para un equipo elegido: rápido, servicios (`-sV`), auditoría (scripts NSE), puertos específicos, detección de SO, web, SSH, SMB, UDP comunes, todos los puertos y scripts NSE de vulnerabilidades.

### Instalación

```
sudo apt install ./cybervaras-recon_1.3.6_arm64.deb
```

Abre **CV-Recon** desde el menú de APPLaunch.

Teclas: `F`/`X` (o flechas) mueven, `C`/Enter acepta, `Z` vuelve, `F1` muestra la ayuda. Las etiquetas de la fila inferior quedan sobre las teclas `4`–`8` bajo la pantalla.

### Permisos

Solo `network`. Para escaneos SYN, detección de SO y descubrimiento ARP sin root, el paquete crea en `postinst` una copia privada de nmap (`/usr/lib/cybervaras-recon/nmap-cap`) con capabilities `cap_net_raw,cap_net_admin,cap_net_bind_service`, y la invoca con `--privileged`. Si no se puede, la app usa nmap normal en modo limitado y lo avisa en pantalla. Tras actualizar el paquete `nmap` del sistema, ejecuta `sudo apt install --reinstall cybervaras-recon` para refrescar la copia.

Los informes y la configuración quedan en `~/.config/CyberVarasRecon/`. Si hay errores, se registran en `error.log` allí mismo.

### Licencia

MIT, ver `LICENSE`. Fuente incluida: JetBrains Mono, SIL Open Font License 1.1 (`assets/fonts/OFL-JetBrainsMono.txt`). Escaneo por [nmap](https://nmap.org).
