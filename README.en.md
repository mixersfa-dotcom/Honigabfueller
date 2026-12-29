[Deutsch](README.md) | **English**

# HONIGWERK – Honey Filling Machine

<img src="logo/honigwerk_logo.png" width="360" alt="HONIGWERK">

Semi-automatic honey filler with an ESP32: a 30 kg servo opens the pinch valve on the honey bucket,
a load cell weighs the jar, and a PID controller guides the flow rate until shortly before the target while
learning how much honey still runs after the valve closes. Operated via a 3.5" IPS touch display, a rotary encoder and a foot switch.

## Contents

| Folder | What |
|---|---|
| `firmware/` | PlatformIO project for the ESP32 (LVGL user interface, control loop, OTA) |
| `firmware/sim/` | PC simulation of the filling control (runs in CI on every push) |
| `doku/display/` | [Display views](doku/display/README.en.md) of all pages, dark and light |
| `hardware/` | Schematic (PNG/SVG/HTML) and bill of materials (MD/CSV) |
| `mechanik/` | Housing design: CadQuery model, STEP, STL, views |
| `windows-app/` | **HonigUpdater.exe** – firmware update over Wi-Fi from the GitHub releases |
| `.github/workflows/` | Builds firmware + app, creates a release for tags `v*` |

## Hardware

AZDelivery ESP32 Dev Kit C (WROOM-32) · Waveshare 3.5" Capacitive Touch LCD (IPS, ST7796S + FT6336U, 3.3 V) ·
NAU7802 + 5 kg load cell · DSSERVO DS3230 via 74AHCT125 · 12 V / 5 A with XL4016 (servo),
MP1584 (5 V), AMS1117 (3.3 V display) and a supercap buffer for power failure. **Schematic and BOM: [`hardware/`](hardware/README.en.md)**

| GPIO | Function | GPIO | Function |
|---|---|---|---|
| 18 | TFT SCK | 21 / 22 | I²C SDA / SCL |
| 23 | TFT MOSI | 34 | Touch INT |
| 5 | TFT CS | 14 | Touch RESET |
| 27 | TFT DC | 35 | NAU7802 DRDY |
| 33 | TFT RESET | 13 | Servo PWM |
| 2 | Servo 2 drip tray (Rev F) | I²C 0x18 | DS2482 → DS18B20 temperature (Rev F) |
| 32 | Backlight | 16 / 17 / 25 | Rotary encoder A / B / button |
| 39 | 12 V monitoring | 26 | Foot switch |
| 36 | Buffer voltage | 4 | Buzzer |
| 19 | Green button (start) | 15 | Red button (stop) |

**Leave GPIO 12 unconnected** (boot strapping pin).

## First flashing (once, via USB)

Either in VS Code / PlatformIO: open `firmware` → *Upload*.
Or without a development environment: write `firmware-full.bin` from the release to address 0x0 with an ESP web flasher
(e.g. *ESP Web Tools* or `esptool.py write_flash 0x0 firmware-full.bin`).

## Updates over Wi-Fi

1. On the device: **Menu → PC / Update → Connect to PC**. The valve closes and filling is locked.
   Wi-Fi is only on in this mode. Without a configured home network the device opens the hotspot
   "Honigabfueller" (password = update password, address 192.168.4.1).
2. On the PC: start **HonigUpdater.exe** → *Search network* → select device → *Start update*.
   The app fetches the latest `firmware.bin` from this repo's releases, verifies it (MD5) and transfers it.
3. The device restarts. If an update fails, the old firmware keeps running.

Default password: `honig1234` – change it on the device under *Menu → PC / Update → Change password*.

## Batch record

**One batch = one honey bucket.** Under *Menu → Bucket → New bucket started* the device asks for the
lot number (suggestion "L" + date, e.g. `L261214`) – the same number goes on the label.
Every jar is stored with time, nominal quantity, actual fill, empty-jar weight and jar type,
including aborted fills. The clock (DS3231 with coin cell) keeps running without power.

- **View on the device:** *Menu → Batch record* – list of batches; tapping one shows mean,
  spread, min/max per jar size, an assessment according to the German FPackV and a bar chart of the deviation
  (red = below nominal quantity).
- **Check weighing:** *Menu → Batch record → Check weighing* – enter samples that were re-weighed on a
  **legally verified (calibrated) scale** (once also the scale's model and verification date).
- **Printing:** on the device *Connect to PC*, in the Windows app tab **Batch record → Fetch from device**.
  The app sets the clock, stores each batch read-only in the archive
  (`Documents\Honigabfueller\Chargen`) and marks it as backed up on the device.
  *View …* shows the print preview, *Print / PDF …* prints (e.g. to "Microsoft Print to PDF"),
  *Save as CSV …* exports all individual values for Excel.
  A sample printout is in the branch [`protokoll-beispiel`](../../tree/protokoll-beispiel).

**What the printout contains:** lot number, product (honey variety), filling period, filling device, check scale,
per nominal quantity and jar type: count, average tare, mean, standard deviation, min, max, negative deviations,
exceedances of TU1 and TU2, result; the check weighings; the chart; optionally all individual values;
field for date and signature.

**Tamper-evident:** closed batches are never changed again. Each carries a SHA-256 checksum
and the checksum of the previous batch (chain). The app verifies both and prints the result –
a batch that was changed later or is missing stands out.

**Important – legal framework (Germany, not legal advice):**
Fill quantities are the responsibility of the **Eichamt** (weights and measures office, Fertigpackungsverordnung FPackV),
labelling and hygiene that of the food inspection authority. The filler's load cell is **not legally verified**; its values are
process values. For fill-quantity control the FPackV requires a suitable, verified measuring instrument –
hence the check weighings on a verified scale. The record meets the usual requirements
for records (per batch, all individual results, mean, negative deviations, standard deviation,
tare, measuring instrument used). Keep it at least until the next official inspection.
How many samples per batch are needed is best asked once at the responsible office.
Outside Germany, check your local prepackage regulations.

## Publishing a new version

On GitHub: **Actions → Build & Release → Run workflow**, enter the version (e.g. `0.2.0`), start.
(Alternatively push a tag `v0.2.0`.) GitHub Actions builds everything and attaches `firmware.bin`, `firmware-full.bin` and `HonigUpdater.exe` to the release.

## First commissioning

1. **Display on 3.3 V** (separate regulator U3) – on the Waveshare module supply and logic level must be the same.
2. **Set up the valve** (menu): set the CLOSED position so the valve is tight but the servo does not hum.
3. **Calibrate the scale**: tare, place reference weight, calibrate.
4. **Teach jars**: 3 empty jars with lid per combination. Jars not taught are marked with **!**
   and are tared individually.
5. **Bucket**: enter its content, *New bucket started*.

If the display looks wrong (colours swapped, touch mirrored), adjust
`CFG_TFT_BGR`, `CFG_TFT_INVERT` or `TOUCH_SWAP_XY / TOUCH_INV_X / TOUCH_INV_Y` in `firmware/src/config.h`.

**Language:** the device menu can be switched between German and English under *Menu → Settings → Language*.

## Safety

- Power failure (12 V < 9 V) → valve closes immediately, energy from the supercap buffer.
- Start only when the buffer has ≥ 5.8 V.
- Overfill, timeout, jar removed, scale silent → valve closed, alarm.
- The control loop runs in its own task (1 ms), independent of the display.
- **No overfilling:** the valve deliberately closes *before* the target (learned after-run + safety margin
  from the measured spread). After settling the jar is re-weighed; if something is missing, short
  top-up pulses of equal length follow (target ≈ 1 g per pulse). A pulse is only given if even an
  unfavourably large pulse (mean + 2 × spread) cannot exceed the limit target + overfill limit.
  If a jar is still below target after 25 pulses, the device reports "Underfilled – check jar".
- **Batch record:** see above.
- **Honey varieties:** up to 5 varieties with their own control values and their own learned data. Preset:
  *Creamy* (spring honey), *Liquid* (summer honey), *Acacia*. Selection under "Bucket & honey variety";
  the current variety is shown on the main screen.
- **Simulation:** `firmware/sim` checks all three varieties with 60 jars each on every build (500/250/125/90 g,
  ±15 % spread of flow rate, thread and after-run). Condition: every jar target ≤ actual ≤ target + 3 g.
