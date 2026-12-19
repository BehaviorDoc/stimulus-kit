// Stimulus Loader firmware.
// ESP32-S3 + Waveshare 3.6inch e-Paper HAT+ (E). Cards arrive from the Stimulus Kit
// web app (through ntfy.sh) or from the loader's own web page. After every load the
// panel is powered off, so it can be unplugged and keeps its image.
#include <stdio.h>
#include <string.h>
#include "esp_heap_caps.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

#include "epd_3in6e.h"
#include "loader.h"

static const char *TAG = "loader";

extern const char index_html_start[] asm("_binary_index_html_start");
extern const char index_html_end[] asm("_binary_index_html_end");

typedef struct {
    job_t job;
    char label[48];
} job_msg_t;

static uint8_t *s_upload;   // filled by uploads and cloud downloads
static uint8_t *s_frame;    // owned by the panel task while it draws
static QueueHandle_t s_jobs;
static volatile bool s_busy;
static volatile int s_last_ms = -1;
static volatile int s_loads;
static volatile bool s_last_ok = true;
static char s_code[12];

uint8_t *loader_upload_buf(void) { return s_upload; }
bool loader_busy(void) { return s_busy; }
int loader_last_ms(void) { return s_last_ms; }
bool loader_last_ok(void) { return s_last_ok; }
int loader_loads(void) { return s_loads; }
const char *loader_code(void) { return s_code; }

// ---------- pairing code ----------

// A random 8-character code made once and kept in flash. The web app sends cards
// to the ntfy topic "stimkit-<code>", so the code is what pairs the two.
static void load_code(void)
{
    nvs_handle_t h;
    ESP_ERROR_CHECK(nvs_open("loader", NVS_READWRITE, &h));
    size_t len = sizeof(s_code);
    if (nvs_get_str(h, "code", s_code, &len) != ESP_OK || strlen(s_code) != 8) {
        static const char alphabet[] = "abcdefghjkmnpqrstuvwxyz23456789";   // no 0/o, 1/l/i
        for (int i = 0; i < 8; i++) s_code[i] = alphabet[esp_random() % (sizeof(alphabet) - 1)];
        s_code[8] = 0;
        nvs_set_str(h, "code", s_code);
        nvs_commit(h);
    }
    nvs_close(h);
    ESP_LOGI(TAG, "pairing code: %s", s_code);
}

// ---------- panel task ----------

static void panel_task(void *arg)
{
    job_msg_t m;
    for (;;) {
        if (xQueueReceive(s_jobs, &m, portMAX_DELAY) != pdTRUE) continue;
        if (m.job == JOB_IMAGE) memcpy(s_frame, s_upload, EPD_BUF_LEN);
        else if (m.job == JOB_CLEAR) epd_fill(s_frame, EPD_WHITE);
        else epd_test_bars(s_frame);

        cloud_report("loading", m.label, -1);
        int64_t t0 = esp_timer_get_time();
        esp_err_t err = epd_show(s_frame);
        s_last_ms = (int)((esp_timer_get_time() - t0) / 1000);
        s_last_ok = (err == ESP_OK);
        if (s_last_ok) s_loads++;
        ESP_LOGI(TAG, "load \"%s\" %s in %d ms", m.label, s_last_ok ? "done" : "FAILED", s_last_ms);
        s_busy = false;
        cloud_report(s_last_ok ? "done" : "failed", m.label, s_last_ms);
    }
}

bool loader_start_job(job_t job, const char *label)
{
    if (s_busy) return false;
    s_busy = true;
    job_msg_t m = {.job = job};
    strlcpy(m.label, label ? label : "", sizeof(m.label));
    xQueueSend(s_jobs, &m, 0);
    return true;
}

// ---------- local web page ----------

static esp_err_t send_busy(httpd_req_t *req)
{
    httpd_resp_set_status(req, "409 Conflict");
    return httpd_resp_sendstr(req, "busy: a load is in progress");
}

static esp_err_t index_get(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html");
    return httpd_resp_send(req, index_html_start, index_html_end - index_html_start - 1);
}

static void json_escape(char *out, size_t len, const char *in)
{
    size_t o = 0;
    for (; *in && o + 2 < len; in++) {
        if (*in == '"' || *in == '\\') out[o++] = '\\';
        if ((unsigned char)*in >= 0x20) out[o++] = *in;
    }
    out[o] = 0;
}

static esp_err_t status_get(httpd_req_t *req)
{
    char ssid[70];
    json_escape(ssid, sizeof(ssid), net_sta_ssid());
    char buf[400];
    snprintf(buf, sizeof(buf),
             "{\"busy\":%s,\"last_ms\":%d,\"last_ok\":%s,\"loads\":%d,\"safe_to_unplug\":%s,"
             "\"sta_ip\":\"%s\",\"sta_ssid\":\"%s\",\"code\":\"%s\",\"cloud\":%s}",
             s_busy ? "true" : "false", s_last_ms, s_last_ok ? "true" : "false", s_loads,
             s_busy ? "false" : "true", net_sta_ip(), ssid, s_code, cloud_connected() ? "true" : "false");
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, buf);
}

static esp_err_t image_post(httpd_req_t *req)
{
    if (s_busy) return send_busy(req);
    if (req->content_len != EPD_BUF_LEN) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "expected 120000 bytes");
        return ESP_FAIL;
    }
    size_t got = 0;
    while (got < EPD_BUF_LEN) {
        int r = httpd_req_recv(req, (char *)s_upload + got, EPD_BUF_LEN - got);
        if (r == HTTPD_SOCK_ERR_TIMEOUT) continue;
        if (r <= 0) return ESP_FAIL;
        got += r;
    }
    if (!loader_start_job(JOB_IMAGE, "local page")) return send_busy(req);
    return httpd_resp_sendstr(req, "loading");
}

static esp_err_t clear_post(httpd_req_t *req)
{
    return loader_start_job(JOB_CLEAR, "clear") ? httpd_resp_sendstr(req, "loading") : send_busy(req);
}

static esp_err_t test_post(httpd_req_t *req)
{
    return loader_start_job(JOB_TEST, "colour test") ? httpd_resp_sendstr(req, "loading") : send_busy(req);
}

static esp_err_t scan_get(httpd_req_t *req)
{
    static char buf[1600];
    net_scan_json(buf, sizeof(buf));
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, buf);
}

// Decodes one application/x-www-form-urlencoded value in place.
static void url_decode(char *s)
{
    char *o = s;
    for (; *s; s++) {
        if (*s == '+') *o++ = ' ';
        else if (*s == '%' && s[1] && s[2]) {
            char hex[3] = {s[1], s[2], 0};
            *o++ = (char)strtol(hex, NULL, 16);
            s += 2;
        } else *o++ = *s;
    }
    *o = 0;
}

static esp_err_t wifi_post(httpd_req_t *req)
{
    char body[256] = {0};
    if (req->content_len >= sizeof(body)) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "too long");
        return ESP_FAIL;
    }
    int got = 0;
    while (got < (int)req->content_len) {
        int r = httpd_req_recv(req, body + got, req->content_len - got);
        if (r <= 0) return ESP_FAIL;
        got += r;
    }
    char ssid[64] = "", pass[96] = "";
    httpd_query_key_value(body, "ssid", ssid, sizeof(ssid));
    httpd_query_key_value(body, "pass", pass, sizeof(pass));
    url_decode(ssid);
    url_decode(pass);
    if (!ssid[0]) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "network name is empty");
        return ESP_FAIL;
    }
    httpd_resp_sendstr(req, "saved: the loader is restarting to join that network");
    vTaskDelay(pdMS_TO_TICKS(500));
    net_save_wifi(ssid, pass);   // restarts
    return ESP_OK;
}

static void start_web(void)
{
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.stack_size = 8192;
    cfg.lru_purge_enable = true;
    httpd_handle_t srv;
    ESP_ERROR_CHECK(httpd_start(&srv, &cfg));
    const httpd_uri_t uris[] = {
        {.uri = "/", .method = HTTP_GET, .handler = index_get},
        {.uri = "/status", .method = HTTP_GET, .handler = status_get},
        {.uri = "/scan", .method = HTTP_GET, .handler = scan_get},
        {.uri = "/image", .method = HTTP_POST, .handler = image_post},
        {.uri = "/clear", .method = HTTP_POST, .handler = clear_post},
        {.uri = "/test", .method = HTTP_POST, .handler = test_post},
        {.uri = "/wifi", .method = HTTP_POST, .handler = wifi_post},
    };
    for (size_t i = 0; i < sizeof(uris) / sizeof(uris[0]); i++) httpd_register_uri_handler(srv, &uris[i]);
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
    load_code();

    s_upload = heap_caps_malloc(EPD_BUF_LEN, MALLOC_CAP_SPIRAM);
    s_frame = heap_caps_malloc(EPD_BUF_LEN, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    if (!s_frame) s_frame = heap_caps_malloc(EPD_BUF_LEN, MALLOC_CAP_SPIRAM);
    if (!s_upload || !s_frame) {
        ESP_LOGE(TAG, "out of memory: is PSRAM enabled (N16R8 board, octal mode)?");
        return;
    }

    ESP_ERROR_CHECK(epd_bus_init());
    s_jobs = xQueueCreate(1, sizeof(job_msg_t));
    xTaskCreate(panel_task, "panel", 4096, NULL, 5, NULL);

    net_start();
    start_web();
    cloud_start();
    ESP_LOGI(TAG, "ready");
}
