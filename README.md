# Honigabfüller

Halbautomatischer Honigabfüller mit ESP32: Ein 30-kg-Servo öffnet den Quetschhahn am Hobbock,
eine Wägezelle misst das Glas, eine PID-Regelung führt die Fließrate bis kurz vors Ziel und
lernt den Nachlauf des Honigs. Bedienung über 3,5"-IPS-Touchdisplay, Drehgeber und Fußtaster.

## Inhalt

| Ordner | Was |
|---|---|
| `firmware/` | PlatformIO-Projekt für den ESP32 (LVGL-Oberfläche, Regelung, OTA) |
| `firmware/sim/` | PC-Simulation der Füllregelung (läuft in der CI bei jedem Push) |
| `hardware/` | Schaltplan (PNG/SVG/HTML) und Stückliste (MD/CSV) |
| `mechanik/` | Gehäuse-Entwurf: CadQuery-Modell, STEP, STL, Ansichten |
| `windows-app/` | **HonigUpdater.exe** – Firmware-Update per WLAN aus den GitHub-Releases |
| `.github/workflows/` | Baut Firmware + App, erstellt bei Tags `v*` ein Release |

## Hardware

AZDelivery ESP32 Dev Kit C (WROOM-32) · Waveshare 3,5" Capacitive Touch LCD (IPS, ST7796S + FT6336U, 3,3 V) ·
NAU7802 + 5-kg-Wägezelle · DSSERVO DS3230 über 74AHCT125 · 12 V / 5 A mit XL4016 (Servo),
MP1584 (5 V), AMS1117 (3,3 V Display) und Supercap-Puffer für Netzausfall. **Schaltplan und Stückliste: [`hardware/`](hardware/)**

| GPIO | Funktion | GPIO | Funktion |
|---|---|---|---|
| 18 | TFT SCK | 21 / 22 | I²C SDA / SCL |
| 23 | TFT MOSI | 34 | Touch INT |
| 5 | TFT CS | 14 | Touch RESET |
| 27 | TFT DC | 35 | NAU7802 DRDY |
| 33 | TFT RESET | 13 | Servo PWM |
| 32 | Backlight | 16 / 17 / 25 | Drehgeber A / B / Taster |
| 39 | 12-V-Überwachung | 26 | Fußtaster |
| 36 | Puffer-Spannung | 4 | Summer |
| 19 | Taster grün (Start) | 15 | Taster rot (Stop) |

**GPIO 12 frei lassen** (Boot-Pin).

## Erstes Aufspielen (einmalig per USB)

Entweder in VS Code / PlatformIO: `firmware` öffnen → *Upload*.
Oder ohne Entwicklungsumgebung: `firmware-full.bin` aus dem Release mit einem ESP-Webflasher
(z. B. *ESP Web Tools* oder `esptool.py write_flash 0x0 firmware-full.bin`) an Adresse 0x0 schreiben.

## Updates per WLAN

1. Am Gerät: **Menü → Update → Update starten**. Der Hahn schließt, Füllen ist gesperrt.
   WLAN ist nur in diesem Modus an. Ohne eingerichtetes Heimnetz öffnet das Gerät den Hotspot
   „Honigabfueller“ (Passwort = Update-Passwort, Adresse 192.168.4.1).
2. Am PC: **HonigUpdater.exe** starten → *Im Netz suchen* → Gerät wählen → *Update starten*.
   Die App holt die neueste `firmware.bin` aus den Releases dieses Repos, prüft sie (MD5) und überträgt sie.
3. Das Gerät startet neu. Schlägt ein Update fehl, läuft die alte Firmware weiter.

Standard-Passwort: `honig1234` – am Gerät unter *Menü → Update → Passwort ändern*.

## Neue Version veröffentlichen

Auf GitHub: **Actions → Build & Release → Run workflow**, Version eintragen (z. B. `0.2.0`), starten.
(Alternativ ein Tag `v0.2.0` pushen.) GitHub Actions baut alles und hängt `firmware.bin`, `firmware-full.bin` und `HonigUpdater.exe` ans Release.

## Erste Inbetriebnahme

1. **Display an 3,3 V** (eigener Regler U3) – beim Waveshare-Modul müssen Versorgung und Logikpegel gleich sein.
2. **Hahn einrichten** (Menü): Stellung ZU so, dass der Hahn dicht ist, der Servo aber nicht brummt.
3. **Waage kalibrieren**: Nullen, Referenzgewicht auflegen, Kalibrieren.
4. **Glas einlernen**: je Kombination 3 leere Gläser mit Deckel. Nicht eingelernte Gläser sind mit **!**
   markiert und werden einzeln tariert.
5. **Hobbock**: Inhalt eintragen, *Neuer Hobbock angesetzt*.

Passt die Darstellung nicht (Farben vertauscht, Touch gespiegelt), in `firmware/src/config.h`
`CFG_TFT_BGR`, `CFG_TFT_INVERT` bzw. `TOUCH_SWAP_XY / TOUCH_INV_X / TOUCH_INV_Y` anpassen.

## Sicherheit

- Netzausfall (12 V < 9 V) → Hahn sofort zu, Energie aus dem Supercap-Puffer.
- Start erst, wenn der Puffer ≥ 5,8 V hat.
- Überfüllung, Zeitüberschreitung, Glas entfernt, Waage stumm → Hahn zu, Alarm.
- Regelung läuft in einem eigenen Task (1 ms), unabhängig von der Anzeige.
- **Keine Überfüllung:** Der Hahn schließt bewusst *vor* dem Ziel (gelernter Nachlauf + Sicherheitsabstand
  aus der gemessenen Streuung). Nach dem Beruhigen wird nachgewogen; fehlt etwas, folgen kurze
  Nachdosier-Impulse gleicher Dauer (Ziel ≈ 1 g je Impuls). Ein Impuls wird nur gegeben, wenn auch ein
  ungünstig großer Impuls (Mittel + 2 × Streuung) die Grenze Soll + Überfüll-Grenze nicht überschreiten kann.
  Liegt ein Glas nach 25 Impulsen noch unter Soll, meldet das Gerät „Unterfüllt – Glas prüfen“.
- **Honigsorten:** bis zu 5 Sorten mit eigenen Regelwerten und eigenem Gelernten. Voreingestellt:
  *Cremig* (Frühtracht), *Flüssig* (Spättracht), *Akazie*. Auswahl unter „Hobbock & Honigsorte“,
  die aktuelle Sorte steht auf dem Hauptbildschirm.
- **Simulation:** `firmware/sim` prüft bei jedem Build alle drei Sorten mit je 60 Gläsern (500/250/125/90 g,
  ±15 % Streuung von Fließrate, Faden und Nachlauf). Bedingung: jedes Glas Soll ≤ Ist ≤ Soll + 3 g.
