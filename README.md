# Storm Tracker

website:  http://localhost:8001.
- only working when connected to esp32 at the moment

ESP32 weather station (MicroPython) with an SSD1306 screen and a live web dashboard.
Built by Emily Geguzinskas in Boca Raton, Florida.

## Hardware

Board: ESP32-D0WD-V3, 4 MB flash, USB port `/dev/cu.wchusbserial*` (CH340 USB chip). The number changes when the cable is replugged (seen: 310, 110, 10); run `ls /dev/cu.wchusbserial*` to find it.

| Part | Pin(s) |
|---|---|
| BMP280 pressure/temp (I2C `0x76`) | SDA → D21, SCL → D22, VCC → 3V3, GND → GND |
| SSD1306 128x64 screen (I2C `0x3C`) | SDA → D21, SCK → D22, VCC → 3V3, GND → GND |
| DHT11 humidity | data → D4 |
| Rain sensor | VCC → D25 (not 3V3), GND → – rail, AO → D34, DO → D35. Blue knob sets the WET threshold. |

The screen and BMP280 share D21/D22 through breadboard rows. 3V3 goes to the breadboard + rail, GND to the – rail.

## Folder contents

| Path | What it is |
|---|---|
| `firmware/main.py` | The program currently on the board (text screen) |
| `firmware/main_text_screen.py` | Same as `main.py` |
| `firmware/main_big_temp_graph.py` | Alternative screen: big temperature + 3 h pressure graph |
| `firmware/main_before_screen.py` | The original program, no screen |
| `firmware/bmp280.py`, `firmware/boot.py` | Other files on the board |
| `firmware/lib/ssd1306.mpy` | Screen driver (goes in `/lib` on the board) |
| `backup/2026-10-16_original_no_screen_4MB.bin` | Full board image before any changes |
| `backup/2026-10-16_with_text_screen_4MB.bin` | Full board image with the text screen |
| `server.py` | Web server: reads the board over USB and serves the three pages below |
| `dashboard.html` | **Live weather** tab (`/`): live readings, charts, About me |
| `hurricane.html` | **Hurricane Lab** tab (`/learn`): 4-mission game about how hurricanes work |
| `storms.html` | **Hurricane Data 101** tab (`/storms`): beginner charts from National Hurricane Center data |
| `build_nhc_data.py` | Turns the NHC data file into `data/nhc_summary.json` for the Data 101 tab |
| `data/hurdat2-atlantic.txt` | NHC HURDAT2 Atlantic storm history, 1851–2025 |
| `data/nhc_summary.json` | Small summary of it that the Data 101 page loads |
| `readings.csv` | Every reading the dashboard has logged |
| `backup/2026-12-16_website/` | Copy of the website files with all three tabs |

## Run the dashboard

```
cd ~/Desktop/storm\ tracker
.venv/bin/python server.py --http 8001
```

Open http://localhost:8001. (Port 8000 is used by another project, FirstDay.) The server finds the board's USB port by itself. Stop it (Ctrl+C) before uploading to the board — only one program can use the USB port.

## Share it publicly (website)

In a second Terminal window, while the server is running:

```
cloudflared tunnel --no-autoupdate --url http://localhost:8001
```

It prints a public address like `https://something.trycloudflare.com`. Anyone can open it while this Mac is on and both commands are running. The address changes every time the tunnel restarts. Free quick tunnels block the live stream, so the page automatically switches to fetching `/latest` every 2 seconds.

## Update the hurricane history (once a year)

NHC publishes the finished season each spring at https://www.nhc.noaa.gov/data/#hurdat. Download the newest Atlantic file (`hurdat2-1851-<year>-....txt`), save it as `data/hurdat2-atlantic.txt`, then run:

```
python3 build_nhc_data.py
```

The "Active storms right now" box needs no updating: the server asks NHC live, at most every 10 minutes.

## Upload a different screen version

```
.venv/bin/mpremote connect /dev/cu.wchusbserial10 fs cp firmware/main_big_temp_graph.py :main.py + reset
```

## Restore a full backup

```
.venv/bin/esptool --port /dev/cu.wchusbserial10 write-flash 0 backup/2026-10-16_with_text_screen_4MB.bin
```

In both commands, replace `wchusbserial10` with the current port name if it has changed.

## Troubleshooting

- **Screen blank / "BMP280 not found" at startup:** the shared D22 (SCL) wire is touching GND or is loose. Unplug USB, check the screen and BMP280 wires in the D21/D22 rows.
- **Rain shows "WET (0%)":** the blue knob on the rain module is set too sensitive; turn it back until the second LED goes out on a dry plate.
- **Dashboard connected but no readings:** the board is stuck at the `>>>` prompt. Stop the server, run `.venv/bin/mpremote connect /dev/cu.wchusbserial10 reset`, start the server again.

## First-time setup on a new computer

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
