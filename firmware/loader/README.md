# Stimulus Loader: phase 1 bench prototype

ESP32-S3 DevKitC-1 (N16R8) + Waveshare 3.6inch e-Paper HAT+ (E).
The ESP32 makes its own Wi-Fi network and serves a web page. Pick a picture or type a word, press
**Load card**, and it is written to the panel. After every load the ESP32 powers the panel off, so you
can unplug it and it keeps the image.

## 1. Wire it

Unplug the ESP32 from USB before wiring. Use the 9-wire cable that came with the HAT+.

| HAT+ wire | ESP32-S3 DevKitC-1 pin |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| DIN | GPIO 11 |
| CLK | GPIO 12 |
| CS | GPIO 10 |
| DC | GPIO 13 |
| RST | GPIO 14 |
| BUSY | GPIO 4 |
| PWR | GPIO 5 |

This is the same pinout as Waveshare's own ESP32-S3 table, so their demo code works with this wiring too.
If your HAT has a small interface switch, leave it on 4-line SPI (the default).
Plug the panel's ribbon into the HAT with the contacts facing the board and close the latch.

## 2. Build and flash (Windows, ESP-IDF 5.5)

Open the **ESP-IDF 5.5 PowerShell** (or CMD) shortcut, then:

```
cd C:\Users\josh\Documents\dev\stimulus-loader
idf.py set-target esp32s3
idf.py build
idf.py -p COM5 flash monitor
```

Replace `COM5` with the board's port (Device Manager > Ports). Use the USB port marked **UART** or **COM**
on the DevKitC-1. Press `Ctrl+]` to leave the monitor.

Optional: `idf.py menuconfig` > **Stimulus Loader** to change the Wi-Fi name and password, or to have it
also join your home Wi-Fi (the name is case-sensitive, 2.4 GHz only). If it joins, the monitor prints its home
address, and you can load cards from any computer on your network. Your home Wi-Fi password is saved in
`sdkconfig` and `build`, so leave those out if you share the project.

## 3. Use it

1. On your phone or laptop, join the Wi-Fi network **StimulusLoader**, password **stimulus123**.
2. Open **http://192.168.10.1/**
3. Press **Colour test** first. You should see six bands: black, white, yellow, red, blue, green. It takes about 15 to 25 s and the panel flashes; that is normal.
4. Choose a picture or type a word, check the preview, press **Load card**.
5. If the image is upside down on the panel, set **Flip** to "Upside down".

The preview shows the dithered result, so what you see is close to what the panel will show.

## 4. Phase 2 test: unplug and keep the image

Only unplug or swap when the page says **"Panel is off: safe to unplug or swap"**.

1. Load a picture. Wait for "safe to unplug", then unplug the board's USB cable for extra safety.
2. Open the HAT's ribbon latch and pull the panel out. It should keep the image.
3. If you have a second raw panel, plug it in, load a different picture, and swap back and forth.
   Each panel keeps its own image. That is the card/loader split proven.

Never pull the ribbon while the page says **Loading**: the panel's high-voltage lines are live then.

## Files

- `main/epd_3in6e.c` panel driver (init sequence from Waveshare's EPD_3in6e reference, MIT licence)
- `main/main.c` Wi-Fi, web server, load queue
- `main/index.html` the loader web page (resizing, dithering, packing to the panel's 4-bit format)

## Troubleshooting

- **"panel stayed busy" in the monitor, or the load fails:** check BUSY (GPIO 4) and PWR (GPIO 5) wires, and the ribbon latch.
- **"out of memory: is PSRAM enabled"**: delete `sdkconfig` and rebuild so `sdkconfig.defaults` (octal PSRAM, 16 MB flash) is applied.
- **Nothing on the page:** make sure your phone stayed on StimulusLoader; some phones drop a Wi-Fi with no internet. Turn off mobile data, or use the home Wi-Fi option.
