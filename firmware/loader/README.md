# Stimulus Loader firmware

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

## 3. Put it on Wi-Fi (once)

1. On a phone or laptop, join the Wi-Fi network **StimulusLoader**, password **stimulus123**.
2. Open **http://192.168.10.1/**. The page shows the loader's **pairing code** (8 characters).
3. Open **Wi-Fi setup**, tap **Find networks**, pick a 2.4 GHz home network or a phone hotspot, type its
   password and tap **Save and restart**. Names are case-sensitive.
4. The loader remembers it. Its page is then also at the address shown in the serial log and on the page.

## 4. Send cards from the Stimulus Kit

First, once: set up card storage (below). Then:

1. Open the kit's **E-paper cards** page (button at the top of the kit, or `cards.html`).
2. Type the pairing code and tap **Pair**. The status line says when the loader was last heard.
3. Pick a picture-bank photo, a word or emoji, or a photo; check the preview; tap **Send to card**.
4. The page stores the card picture in the kit's Supabase storage and adds a job to the `card_jobs` table.
   The loader checks for new jobs every 2 seconds, downloads the picture, writes it (about 16 s in colour)
   and reports **Card loaded** back through ntfy.sh.

ntfy.sh refuses card-sized files and any message sent from the kit's web page ("403 blocked"; the browser
shows only "Load failed" or "Can't reach the relay"), so it now only carries the loader's status. The loader
only follows https links to hosts ending in `.supabase.co` (`LOADER_CARD_HOST_SUFFIX` in menuconfig; the
project URL and publishable key are `LOADER_SUPABASE_URL` / `LOADER_SUPABASE_KEY`). Anyone with the pairing
code could send to the loader, and stored cards are public to anyone with their (random) link: send stimulus
pictures only, never photos of a learner, their family or home.

### Set up card storage (once)

1. Create a free project at https://supabase.com (any name, e.g. `stimulus-kit`).
2. In the project, open **SQL Editor**, paste all of `supabase/setup.sql` from this repo and press **Run**;
   then do the same with `supabase/002_card_jobs.sql`.
   It makes a public `cards` bucket that only accepts 120000-byte card files and lets the page upload,
   but not list, overwrite or delete.
3. Open **Project Settings > API**, copy the **Project URL** and the **publishable** key (or legacy **anon public** key) into
   `cards-config.js` at the top of this repo, and commit. The anon key is safe to publish: it can only do
   what `setup.sql` allows.

The loader's own page still works for direct loads, the colour test and Wi-Fi setup.

## 5. Unplug test: unplug and keep the image

Only unplug or swap when the page says **"Panel is off: safe to unplug or swap"**.

1. Load a picture. Wait for "safe to unplug", then unplug the board's USB cable for extra safety.
2. Open the HAT's ribbon latch and pull the panel out. It should keep the image.
3. If you have a second raw panel, plug it in, load a different picture, and swap back and forth.
   Each panel keeps its own image. That is the card/loader split proven.

Never pull the ribbon while the page says **Loading**: the panel's high-voltage lines are live then.

## Files

- `main/epd_3in6e.c` panel driver (init sequence from Waveshare's EPD_3in6e reference, MIT licence)
- `main/main.c` card queue, pairing code, the loader's own web page
- `main/net.c` Wi-Fi: setup network at 192.168.10.1 plus saved home Wi-Fi
- `main/cloud.c` cards from the web app through ntfy.sh, status back to it
- `main/index.html` the loader web page (resizing, dithering, packing to the panel's 4-bit format)

## Troubleshooting

- **"panel stayed busy" in the monitor, or the load fails:** check BUSY (GPIO 4) and PWR (GPIO 5) wires, and the ribbon latch.
- **"out of memory: is PSRAM enabled"**: delete `sdkconfig` and rebuild so `sdkconfig.defaults` (octal PSRAM, 16 MB flash) is applied.
- **Nothing on the page:** make sure your phone stayed on StimulusLoader; some phones drop a Wi-Fi with no internet. Turn off mobile data, or use the home Wi-Fi option.
