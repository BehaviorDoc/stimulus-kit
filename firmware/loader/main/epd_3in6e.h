// Driver for the Waveshare 3.6inch e-Paper (E), Spectra 6, 400 x 600 native (portrait).
// Init and refresh sequences follow Waveshare's EPD_3in6e reference driver (MIT licence).
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "esp_err.h"

#define EPD_WIDTH   400                 // native width in pixels
#define EPD_HEIGHT  600                 // native height in pixels
#define EPD_BUF_LEN (EPD_WIDTH / 2 * EPD_HEIGHT)   // 4 bits per pixel = 120000 bytes

// 4-bit colour codes. Even x goes in the high nibble of each byte.
#define EPD_BLACK   0x0
#define EPD_WHITE   0x1
#define EPD_YELLOW  0x2
#define EPD_RED     0x3
#define EPD_BLUE    0x5
#define EPD_GREEN   0x6

// Wiring (ESP32-S3), matching Waveshare's ESP32-S3 table.
#define EPD_PIN_MOSI 11
#define EPD_PIN_SCK  12
#define EPD_PIN_CS   10
#define EPD_PIN_DC   13
#define EPD_PIN_RST  14
#define EPD_PIN_BUSY 4
#define EPD_PIN_PWR  5

esp_err_t epd_bus_init(void);

// Powers the panel up, writes a full frame, refreshes, then powers the panel off.
// After it returns the panel is unpowered and safe to unplug. Blocks ~15-25 s.
esp_err_t epd_show(const uint8_t *frame);

// Fills a frame buffer with one colour.
void epd_fill(uint8_t *frame, uint8_t color);

// Draws six colour bars (black, white, yellow, red, blue, green) into a frame.
void epd_test_bars(uint8_t *frame);
