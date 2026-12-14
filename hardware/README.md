# Hardware

| Datei | Inhalt |
|---|---|
| [schaltplan.png](schaltplan.png) / [schaltplan.svg](schaltplan.svg) | Schaltplan Rev B (Netzlabel-Stil: gleiche Beschriftung = verbunden) |
| [schaltplan.html](schaltplan.html) | Schaltplan mit Pinbelegung und Prüfhinweisen (im Browser öffnen) |
| [stueckliste.md](stueckliste.md) / [stueckliste.csv](stueckliste.csv) | Stückliste (48 Positionen) |
| `schaltplan_generator.py` + `schaltplan_daten.json` | Quelle: `python3 schaltplan_generator.py schaltplan_daten.json schaltplan` erzeugt SVG + HTML neu |

![Schaltplan](schaltplan.png)

## Vor dem ersten Einschalten

1. Display nur an 5 V, ESP32 getrennt: an CTP_SDA/CTP_SCL höchstens 3,3 V messen.
2. XL4016 ohne Last auf 6,5 V einstellen, Poti sichern. MP1584 auf 5,0 V.
3. Supercaps nur mit Balancer betreiben.
4. GPIO 12 frei lassen.
