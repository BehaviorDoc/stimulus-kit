// Cards from the Stimulus Kit web app, relayed through ntfy.sh.
//
//   web app  --upload frame-->             Supabase storage, bucket "cards"
//   web app  --POST "card <link>"-->       ntfy.sh/stimkit-<code>
//   loader   <--streaming subscription---  ntfy.sh/stimkit-<code>/json
//   loader   --GET link-->                 120000-byte 4-bit frame, written to the card
//   loader   --POST status JSON-->         ntfy.sh/stimkit-<code>-s  (web app listens)
//
// ntfy.sh refuses card-sized file attachments, so it only carries the short text
// note; the loader only follows https links to CONFIG_LOADER_CARD_HOST_SUFFIX.
// ntfy.sh is a free public relay: anyone who knows the code can send to this loader.
// Fine for stimulus pictures, not for client information. ntfy.sh's free tier allows
// a few hundred messages a day, so the loader only reports when something happens
// (online, loading, done/failed) and sends no heartbeat.
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "cJSON.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

#include "epd_3in6e.h"
#include "loader.h"

static const char *TAG = "cloud";
#define SERVER "https://ntfy.sh"

typedef struct {
    char state[12];
    char label[48];
    int ms;
} report_t;

static QueueHandle_t s_reports;
static volatile bool s_connected;
static char s_topic[32];
static char s_last_id[32];

bool cloud_connected(void) { return s_connected; }

void cloud_report(const char *state, const char *label, int ms)
{
    if (!s_reports) return;
    report_t r = {.ms = ms};
    strlcpy(r.state, state, sizeof(r.state));
    strlcpy(r.label, label ? label : "", sizeof(r.label));
    xQueueSend(s_reports, &r, 0);   // drop if full: status is best effort
}

static void publish_status(const report_t *r)
{
    cJSON *o = cJSON_CreateObject();
    cJSON_AddStringToObject(o, "state", r->state);
    cJSON_AddStringToObject(o, "label", r->label);
    if (r->ms >= 0) cJSON_AddNumberToObject(o, "ms", r->ms);
    cJSON_AddBoolToObject(o, "busy", loader_busy());
    cJSON_AddNumberToObject(o, "loads", loader_loads());
    char *body = cJSON_PrintUnformatted(o);
    cJSON_Delete(o);
    if (!body) return;

    char url[96];
    snprintf(url, sizeof(url), SERVER "/%s-s", s_topic);
    esp_http_client_config_t cfg = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 10000,
        .crt_bundle_attach = esp_crt_bundle_attach,
    };
    esp_http_client_handle_t c = esp_http_client_init(&cfg);
    esp_http_client_set_post_field(c, body, strlen(body));
    esp_err_t err = esp_http_client_perform(c);
    if (err != ESP_OK) ESP_LOGW(TAG, "status post failed: %s", esp_err_to_name(err));
    esp_http_client_cleanup(c);
    cJSON_free(body);
}

static void report_task(void *arg)
{
    report_t r;
    for (;;) {
        if (xQueueReceive(s_reports, &r, portMAX_DELAY) != pdTRUE) continue;
        if (net_wait_connected(1000)) publish_status(&r);
    }
}

// Downloads an attachment straight into the loader's upload buffer.
static bool download_frame(const char *url)
{
    uint8_t *buf = loader_upload_buf();
    esp_http_client_config_t cfg = {
        .url = url,
        .timeout_ms = 20000,
        .crt_bundle_attach = esp_crt_bundle_attach,
        .buffer_size = 4096,
    };
    esp_http_client_handle_t c = esp_http_client_init(&cfg);
    bool ok = false;
    if (esp_http_client_open(c, 0) == ESP_OK) {
        int64_t len = esp_http_client_fetch_headers(c);
        int status = esp_http_client_get_status_code(c);
        if (status == 200 && (len < 0 || len == EPD_BUF_LEN)) {
            size_t got = 0;
            while (got < EPD_BUF_LEN) {
                int n = esp_http_client_read(c, (char *)buf + got, EPD_BUF_LEN - got);
                if (n <= 0) break;
                got += n;
            }
            ok = (got == EPD_BUF_LEN);
            if (!ok) ESP_LOGW(TAG, "attachment cut short: %u of %d bytes", (unsigned)got, EPD_BUF_LEN);
        } else {
            ESP_LOGW(TAG, "attachment fetch: HTTP %d, %lld bytes", status, (long long)len);
        }
    }
    esp_http_client_close(c);
    esp_http_client_cleanup(c);
    return ok;
}

// True for https://<host ending in CONFIG_LOADER_CARD_HOST_SUFFIX>/...
static bool card_url_allowed(const char *url)
{
    const char *p = "https://";
    if (strncmp(url, p, strlen(p)) != 0) return false;
    const char *host = url + strlen(p);
    size_t host_len = strcspn(host, "/:?#");
    const char *suffix = CONFIG_LOADER_CARD_HOST_SUFFIX;
    size_t n = strlen(suffix);
    return n > 0 && host_len > n && strncmp(host + host_len - n, suffix, n) == 0;
}

static void load_from_url(const char *url, const char *label)
{
    if (loader_busy()) {
        ESP_LOGW(TAG, "busy, dropping \"%s\"", label);
        cloud_report("busy", label, -1);
        return;
    }
    ESP_LOGI(TAG, "card \"%s\" received, downloading", label);
    if (download_frame(url)) loader_start_job(JOB_IMAGE, label);
    else cloud_report("failed", "download failed", -1);
}

static void handle_line(const char *line)
{
    cJSON *msg = cJSON_Parse(line);
    if (!msg) return;
    const cJSON *event = cJSON_GetObjectItem(msg, "event");
    const cJSON *id = cJSON_GetObjectItem(msg, "id");
    if (!cJSON_IsString(event) || strcmp(event->valuestring, "message") != 0) goto done;
    if (cJSON_IsString(id)) strlcpy(s_last_id, id->valuestring, sizeof(s_last_id));

    const cJSON *title = cJSON_GetObjectItem(msg, "title");
    const char *label = cJSON_IsString(title) ? title->valuestring : "card";
    const cJSON *att = cJSON_GetObjectItem(msg, "attachment");
    const cJSON *url = att ? cJSON_GetObjectItem(att, "url") : NULL;
    const cJSON *size = att ? cJSON_GetObjectItem(att, "size") : NULL;
    if (!cJSON_IsString(url)) {
        // Plain text commands: "ping" (the web app's "Check loader"), "test", "clear".
        const cJSON *text = cJSON_GetObjectItem(msg, "message");
        const char *t = cJSON_IsString(text) ? text->valuestring : "";
        if (strncmp(t, "card ", 5) == 0) {
            // A card stored in the kit's own storage: "card https://<project>.supabase.co/...".
            if (card_url_allowed(t + 5)) load_from_url(t + 5, label);
            else {
                ESP_LOGW(TAG, "ignoring card link to another site");
                cloud_report("failed", "card link not allowed", -1);
            }
        } else if (strcmp(t, "ping") == 0) cloud_report(loader_busy() ? "loading" : "online", "", -1);
        else if (strcmp(t, "test") == 0 && !loader_start_job(JOB_TEST, "colour test")) cloud_report("busy", "", -1);
        else if (strcmp(t, "clear") == 0 && !loader_start_job(JOB_CLEAR, "clear")) cloud_report("busy", "", -1);
        goto done;
    }
    if (cJSON_IsNumber(size) && size->valueint != EPD_BUF_LEN) {
        ESP_LOGW(TAG, "ignoring attachment of %d bytes (expected %d)", size->valueint, EPD_BUF_LEN);
        cloud_report("failed", "wrong file size", -1);
        goto done;
    }
    load_from_url(url->valuestring, label);
done:
    cJSON_Delete(msg);
}

// One long-lived streaming subscription (ntfy sends a keepalive every ~45 s).
static void stream_task(void *arg)
{
    static char buf[1024];
    static char line[2048];
    for (;;) {
        if (!net_wait_connected(30000)) continue;
        char url[128];
        // After a reconnect, pick up anything sent since the last card we saw,
        // so a card sent during a Wi-Fi blip isn't lost. First connect: new cards only.
        if (s_last_id[0]) snprintf(url, sizeof(url), SERVER "/%s/json?since=%s", s_topic, s_last_id);
        else snprintf(url, sizeof(url), SERVER "/%s/json", s_topic);
        esp_http_client_config_t cfg = {
            .url = url,
            .timeout_ms = 70000,
            .crt_bundle_attach = esp_crt_bundle_attach,
            .buffer_size = 1024,
        };
        esp_http_client_handle_t c = esp_http_client_init(&cfg);
        if (esp_http_client_open(c, 0) == ESP_OK && esp_http_client_fetch_headers(c) >= 0 &&
            esp_http_client_get_status_code(c) == 200) {
            s_connected = true;
            ESP_LOGI(TAG, "listening for cards (pairing code %s)", loader_code());
            cloud_report("online", "", -1);
            size_t line_len = 0;
            for (;;) {
                int n = esp_http_client_read(c, buf, sizeof(buf));
                if (n <= 0) break;
                for (int i = 0; i < n; i++) {
                    if (buf[i] == '\n') {
                        line[line_len] = 0;
                        if (line_len) handle_line(line);
                        line_len = 0;
                    } else if (line_len < sizeof(line) - 1) {
                        line[line_len++] = buf[i];
                    }
                }
            }
            ESP_LOGW(TAG, "card stream closed, reconnecting");
        } else {
            ESP_LOGW(TAG, "can't reach ntfy.sh (HTTP %d)", esp_http_client_get_status_code(c));
        }
        s_connected = false;
        esp_http_client_close(c);
        esp_http_client_cleanup(c);
        vTaskDelay(pdMS_TO_TICKS(5000));
    }
}

void cloud_start(void)
{
    snprintf(s_topic, sizeof(s_topic), "stimkit-%s", loader_code());
    s_reports = xQueueCreate(6, sizeof(report_t));
    xTaskCreate(stream_task, "cloud_rx", 8192, NULL, 4, NULL);
    xTaskCreate(report_task, "cloud_tx", 6144, NULL, 3, NULL);
}
