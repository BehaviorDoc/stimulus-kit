// Waveshare 3.6inch e-Paper (E) driver for ESP-IDF.
// Command sequences are taken from Waveshare's EPD_3in6e.cpp (MIT licence).
#include "epd_3in6e.h"

#include <string.h>
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "epd";
static spi_device_handle_t s_spi;

#define CHUNK 4092
#define BUSY_TIMEOUT_MS 60000

static void delay_ms(int ms) { vTaskDelay(pdMS_TO_TICKS(ms)); }

static void spi_write(const uint8_t *data, size_t len)
{
    while (len > 0) {
        size_t n = len > CHUNK ? CHUNK : len;
        spi_transaction_t t = {.length = n * 8, .tx_buffer = data};
        ESP_ERROR_CHECK(spi_device_polling_transmit(s_spi, &t));
        data += n;
        len -= n;
    }
}

static void cmd(uint8_t c)
{
    gpio_set_level(EPD_PIN_DC, 0);
    spi_write(&c, 1);
}

static void data(const uint8_t *d, size_t len)
{
    gpio_set_level(EPD_PIN_DC, 1);
    spi_write(d, len);
}

#define CMD_DATA(c, ...) do { \
        static const uint8_t _d[] = {__VA_ARGS__}; \
        cmd(c); data(_d, sizeof(_d)); \
    } while (0)

// BUSY is LOW while the controller is working, HIGH when idle.
static esp_err_t wait_idle(void)
{
    int64_t start = esp_timer_get_time();
    while (gpio_get_level(EPD_PIN_BUSY) == 0) {
        if ((esp_timer_get_time() - start) / 1000 > BUSY_TIMEOUT_MS) {
            ESP_LOGE(TAG, "panel stayed busy for %d s: check wiring and that PWR is connected", BUSY_TIMEOUT_MS / 1000);
            return ESP_ERR_TIMEOUT;
        }
        delay_ms(10);
    }
    delay_ms(100);
    return ESP_OK;
}

esp_err_t epd_bus_init(void)
{
    gpio_config_t out = {
        .pin_bit_mask = (1ULL << EPD_PIN_DC) | (1ULL << EPD_PIN_RST) | (1ULL << EPD_PIN_PWR),
        .mode = GPIO_MODE_OUTPUT,
    };
    ESP_ERROR_CHECK(gpio_config(&out));
    gpio_config_t in = {
        .pin_bit_mask = 1ULL << EPD_PIN_BUSY,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&in));
    gpio_set_level(EPD_PIN_PWR, 0);   // panel starts unpowered
    gpio_set_level(EPD_PIN_RST, 0);

    spi_bus_config_t bus = {
        .mosi_io_num = EPD_PIN_MOSI,
        .miso_io_num = -1,
        .sclk_io_num = EPD_PIN_SCK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = CHUNK,
    };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
    spi_device_interface_config_t dev = {
        .clock_speed_hz = 8 * 1000 * 1000,
        .mode = 0,
        .spics_io_num = EPD_PIN_CS,
        .queue_size = 1,
    };
    return spi_bus_add_device(SPI2_HOST, &dev, &s_spi);
}

static esp_err_t panel_init(void)
{
    gpio_set_level(EPD_PIN_PWR, 1);
    delay_ms(50);
    gpio_set_level(EPD_PIN_RST, 1);
    delay_ms(200);
    gpio_set_level(EPD_PIN_RST, 0);
    delay_ms(20);
    gpio_set_level(EPD_PIN_RST, 1);
    delay_ms(200);
    esp_err_t err = wait_idle();
    if (err != ESP_OK) return err;
    delay_ms(30);

    CMD_DATA(0xAA, 0x49, 0x55, 0x20, 0x08, 0x09, 0x18);
    CMD_DATA(0x01, 0x3F);
    CMD_DATA(0x00, 0x5F, 0x69);
    CMD_DATA(0x05, 0x40, 0x1F, 0x1F, 0x2C);
    CMD_DATA(0x08, 0x6F, 0x1F, 0x1F, 0x22);
    CMD_DATA(0x06, 0x6F, 0x1F, 0x17, 0x17);
    CMD_DATA(0x03, 0x00, 0x54, 0x00, 0x44);
    CMD_DATA(0x60, 0x02, 0x00);
    CMD_DATA(0x30, 0x08);                    // PLL, required on v2 controller
    CMD_DATA(0x50, 0x3F);
    CMD_DATA(0x61, 0x01, 0x90, 0x02, 0x58);  // 400 x 600
    CMD_DATA(0xE3, 0x2F);
    CMD_DATA(0x84, 0x01);
    return wait_idle();
}

static void panel_off(void)
{
    CMD_DATA(0x07, 0xA5);                    // deep sleep
    delay_ms(100);
    gpio_set_level(EPD_PIN_RST, 0);
    gpio_set_level(EPD_PIN_DC, 0);
    gpio_set_level(EPD_PIN_PWR, 0);          // cut panel power: safe to unplug
}

esp_err_t epd_show(const uint8_t *frame)
{
    esp_err_t err = panel_init();
    if (err != ESP_OK) goto out;

    cmd(0x10);
    data(frame, EPD_BUF_LEN);

    cmd(0x04);                               // power on
    if ((err = wait_idle()) != ESP_OK) goto out;
    delay_ms(200);
    CMD_DATA(0x06, 0x6F, 0x1F, 0x16, 0x29);  // second booster setting
    delay_ms(200);
    CMD_DATA(0x12, 0x00);                    // refresh
    if ((err = wait_idle()) != ESP_OK) goto out;
    CMD_DATA(0x02, 0x00);                    // power off
    err = wait_idle();
out:
    panel_off();
    return err;
}

void epd_fill(uint8_t *frame, uint8_t color)
{
    memset(frame, (color << 4) | color, EPD_BUF_LEN);
}

void epd_test_bars(uint8_t *frame)
{
    static const uint8_t colors[6] = {EPD_BLACK, EPD_WHITE, EPD_YELLOW, EPD_RED, EPD_BLUE, EPD_GREEN};
    const size_t row_bytes = EPD_WIDTH / 2;
    for (int y = 0; y < EPD_HEIGHT; y++) {
        uint8_t c = colors[y * 6 / EPD_HEIGHT];
        memset(frame + y * row_bytes, (c << 4) | c, row_bytes);
    }
}
