# CyberVaras Recon

**EN** · [ES](#español)

nmap-based network recon and quick security audit for the **M5Stack CardputerZero**, running on its own 320×170 LCD. Part of the CyberVaras cybersecurity track (CITT · DUOC UC).

> **Educational and defensive use only.** Scan only networks you own or are explicitly authorized to test. The app keeps a scope list and asks for confirmation before scanning any new network.

## Features

- **Scan my network**: detects the connected network (WiFi or USB-Ethernet cable), finds live hosts and scans their top 100 ports.
- **Pick a host, run a targeted scan**: quick, services (`-sV`), audit (NSE), specific ports, OS, web, SSH, SMB, common UDP, all ports, NSE vulnerabilities.
- **Findings engine**: risky services (Telnet, FTP, SMB, VNC, RDP, databases…), weak SSH algorithms, obsolete TLS, expired/self-signed certificates, missing HTTP headers, NSE `VULNERABLE` results.
- **Live progress** (bar, ETA, hosts found), **hosts ranked by risk** with severity badges (`C` critical, `A` high, `M` medium, `B` low) and a status line with network and scope (colors only where the terminal supports them).
- **Reports** saved as JSON + Markdown in `~/.config/CyberVarasRecon/data`.
- **Scope guard** with an authorized-networks list.
- **English / Spanish** interface: menu *Idioma / Language* (default follows the system locale).
- Stdlib Python + nmap only; light on RAM (about 10–15 MB for the UI).

## Install

```
sudo apt install ./cybervaras-recon_1.3.6_arm64.deb
```

Open **CyberVaras Recon** from the APPLaunch menu. Keys: `f`/`x` (or arrows) move, `c`/Enter accepts, `z`/`q` goes back. The labels at the bottom line up with number keys `4`–`8` under the screen (4 up, 5 down, 6 OK, 7 back).

## CLI

```
cybervaras-recon                            # TUI (what the launcher runs)
python3 /usr/lib/cybervaras-recon/recon.py info
python3 /usr/lib/cybervaras-recon/recon.py host 192.168.1.10 --profile audit
python3 /usr/lib/cybervaras-recon/recon.py report --lang en
```

## Build

```
python3 build_deb.py        # needs dpkg-deb; writes dist/cybervaras-recon_1.3.6_arm64.deb
```

Store screenshots (320×170) can be captured on the device with `tools/fbshot.py`.

## Permissions

`network` only. No background service. The app runs **as the normal user, never as root**. For SYN scans, OS detection and ARP discovery the package creates, in `postinst`, a private copy of nmap (`/usr/lib/cybervaras-recon/nmap-cap`, group `pi`, mode 0750) with file capabilities `cap_net_raw,cap_net_admin,cap_net_bind_service`, and calls it with `--privileged`. If that is not possible the app falls back to plain nmap in limited mode and warns on screen. After upgrading the system `nmap` package, run `sudo apt install --reinstall cybervaras-recon` to refresh the copy.

## License

MIT, see `LICENSE`.

---

## Español

Reconocimiento de red y auditoría rápida basados en nmap para el **M5Stack CardputerZero**, ejecutándose en su propia pantalla LCD de 320×170. Parte del track de ciberseguridad CyberVaras (CITT · DUOC UC).

> **Uso educativo y defensivo.** Escanee solo redes propias o con autorización explícita. La app mantiene una lista de alcance y pide confirmación antes de escanear una red nueva.

### Funciones

- **Escanear mi red**: detecta la red conectada (WiFi o cable USB-Ethernet), encuentra hosts activos y escanea sus 100 puertos más comunes.
- **Elegir un host y hacer un escaneo específico**: rápido, servicios (`-sV`), auditoría (NSE), puertos específicos, SO, web, SSH, SMB, UDP comunes, todos los puertos, vulnerabilidades NSE.
- **Motor de hallazgos**: servicios riesgosos (Telnet, FTP, SMB, VNC, RDP, bases de datos…), algoritmos SSH débiles, TLS obsoleto, certificados vencidos o autofirmados, cabeceras HTTP ausentes, resultados NSE `VULNERABLE`.
- **Progreso en vivo** (barra, tiempo estimado, hosts encontrados), **hosts ordenados por riesgo** con insignias de severidad (`C`rítica, `A`lta, `M`edia, `B`aja) y línea de estado con red y alcance.
- **Informes** guardados en JSON y Markdown en `~/.config/CyberVarasRecon/data`.
- **Guardia de alcance** con lista de redes autorizadas.
- Interfaz en **español e inglés**: menú *Idioma / Language* (por defecto sigue el idioma del sistema).
- Solo Python estándar y nmap; liviana en RAM (unos 10–15 MB la interfaz).

### Instalación

```
sudo apt install ./cybervaras-recon_1.3.6_arm64.deb
```

Abra **CyberVaras Recon** desde el menú de APPLaunch. Teclas: `f`/`x` (o flechas) mueven, `c`/Enter acepta, `z`/`q` vuelve. Las etiquetas de la fila inferior coinciden con las teclas numéricas `4`–`8` bajo la pantalla (4 sube, 5 baja, 6 OK, 7 atrás).

### Permisos

Solo `network`. Sin servicio en segundo plano. La app corre **con el usuario normal, nunca como root**. Para escaneos SYN, detección de SO y descubrimiento ARP, el paquete crea en `postinst` una copia privada de nmap (`/usr/lib/cybervaras-recon/nmap-cap`, grupo `pi`, modo 0750) con capabilities `cap_net_raw,cap_net_admin,cap_net_bind_service`, y la invoca con `--privileged`. Si no se puede, la app usa nmap normal en modo limitado y lo avisa en pantalla. Tras actualizar el paquete `nmap` del sistema, ejecute `sudo apt install --reinstall cybervaras-recon` para refrescar la copia.

### Licencia

MIT, ver `LICENSE`.
