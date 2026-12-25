**Deutsch** | [English](README.en.md)

# Hardware

| Datei | Inhalt |
|---|---|
| [schaltplan.png](schaltplan.png) / [schaltplan.svg](schaltplan.svg) | Schaltplan Rev D (Netzlabel-Stil: gleiche Beschriftung = verbunden) |
| [schaltplan.html](schaltplan.html) | Schaltplan mit Pinbelegung und Prüfhinweisen (im Browser öffnen) |
| [stueckliste.md](stueckliste.md) / [stueckliste.csv](stueckliste.csv) | Stückliste |
| `schaltplan_generator.py` + `schaltplan_daten.json` | Quelle: `python3 schaltplan_generator.py schaltplan_daten.json schaltplan` erzeugt SVG + HTML neu |

![Schaltplan](schaltplan.png)

## Vor dem ersten Einschalten

1. Display (Waveshare 3,5") an 3,3 V aus U3 betreiben – Versorgung und Logikpegel müssen gleich sein.
2. XL4016 ohne Last auf 6,5 V einstellen, Poti sichern. MP1584 auf 5,0 V.
3. Supercaps nur mit Balancer betreiben.
4. GPIO 12 frei lassen.
