// Cards from the Stimulus Kit web app, through the kit's Supabase project.
//
//   web app  --upload frame-->             Supabase storage, bucket "cards"
//   web app  --add job row-->              Supabase table card_jobs (card / ping / test / clear)
//   loader   --every 2 s: next_card_jobs-> Supabase (its own jobs only)
//   loader   --GET card link-->            120000-byte 4-bit frame, written to the card
//   loader   --POST status JSON-->         ntfy.sh/stimkit-<code>-s  (web app listens)
//
// The loader only follows https links to CONFIG_LOADER_CARD_HOST_SUFFIX. Anyone who
// knows the pairing code can send to this loader: stimulus pictures only, never client
// information. ntfy.sh refuses card files and messages from the web page, so it only
// carries the loader's status (online, loading, done/failed; no heartbeat).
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

// ---- receiving jobs: poll the kit's Supabase table card_jobs ----
static char s_resp[2048];
static int s_resp_len;
static long long s_last_job;

static esp_err_t on_http(esp_http_client_event_t *e)
{
    if (e->event_id == HTTP_EVENT_ON_DATA && s_resp_len + e->data_len < (int)sizeof(s_resp)) {
        memcpy(s_resp + s_resp_len, e->data, e->data_len);
        s_resp_len += e->data_len;
    }
    return ESP_OK;
}

static void handle_job(const cJSON *job)
{
    const cJSON *id = cJSON_GetObjectItem(job, "id");
    const cJSON *kind = cJSON_GetObjectItem(job, "kind");
    const cJSON *url = cJSON_GetObjectItem(job, "url");
    const cJSON *label = cJSON_GetObjectItem(job, "label");
    if (!cJSON_IsNumber(id) || !cJSON_IsString(kind)) return;
    if ((long long)id->valuedouble > s_last_job) s_last_job = (long long)id->valuedouble;
    const char *k = kind->valuestring;
    const char *l = cJSON_IsString(label) ? label->valuestring : "card";
    if (strcmp(k, "card") == 0 && cJSON_IsString(url)) {
        if (card_url_allowed(url->valuestring)) load_from_url(url->valuestring, l);
        else {
            ESP_LOGW(TAG, "ignoring card link to another site");
            cloud_report("failed", "card link not allowed", -1);
        }
    } else if (strcmp(k, "ping") == 0) cloud_report(loader_busy() ? "loading" : "online", "", -1);
    else if (strcmp(k, "test") == 0 && !loader_start_job(JOB_TEST, "colour test")) cloud_report("busy", "", -1);
    else if (strcmp(k, "clear") == 0 && !loader_start_job(JOB_CLEAR, "clear")) cloud_report("busy", "", -1);
}

// Asks for new jobs every POLL_MS over one kept-alive HTTPS connection.
#define POLL_MS 2000
static void poll_task(void *arg)
{
    const char *url = CONFIG_LOADER_SUPABASE_URL "/rest/v1/rpc/next_card_jobs";
    const char *key = CONFIG_LOADER_SUPABASE_KEY;
    esp_http_client_handle_t c = NULL;
    int failures = 0;
    for (;;) {
        if (!net_wait_connected(30000)) continue;
        if (!c) {
            esp_http_client_config_t cfg = {
                .url = url,
                .method = HTTP_METHOD_POST,
                .timeout_ms = 15000,
                .crt_bundle_attach = esp_crt_bundle_attach,
                .event_handler = on_http,
                .keep_alive_enable = true,
            };
            c = esp_http_client_init(&cfg);
            esp_http_client_set_header(c, "apikey", key);
            if (strncmp(key, "eyJ", 3) == 0) {
                char auth[300];
                snprintf(auth, sizeof(auth), "Bearer %s", key);
                esp_http_client_set_header(c, "Authorization", auth);
            }
            esp_http_client_set_header(c, "Content-Type", "application/json");
        }
        char body[96];
        snprintf(body, sizeof(body), "{\"p_code\":\"%s\",\"p_after\":%lld}", loader_code(), s_last_job);
        esp_http_client_set_post_field(c, body, strlen(body));
        s_resp_len = 0;
        esp_err_t err = esp_http_client_perform(c);
        int status = esp_http_client_get_status_code(c);
        if (err == ESP_OK && status == 200) {
            if (!s_connected) {
                s_connected = true;
                failures = 0;
                ESP_LOGI(TAG, "listening for cards (pairing code %s)", loader_code());
                cloud_report("online", "", -1);
            }
            s_resp[s_resp_len] = 0;
            cJSON *arr = cJSON_Parse(s_resp);
            const cJSON *job;
            if (cJSON_IsArray(arr)) cJSON_ArrayForEach(job, arr) handle_job(job);
            cJSON_Delete(arr);
            vTaskDelay(pdMS_TO_TICKS(POLL_MS));
        } else {
            if (failures++ % 15 == 0)
                ESP_LOGW(TAG, "can't reach card storage (%s, HTTP %d)", esp_err_to_name(err), status);
            s_connected = false;
            esp_http_client_cleanup(c);
            c = NULL;
            vTaskDelay(pdMS_TO_TICKS(failures < 5 ? 3000 : 20000));
        }
    }
}

void cloud_start(void)
{
    snprintf(s_topic, sizeof(s_topic), "stimkit-%s", loader_code());
    s_reports = xQueueCreate(6, sizeof(report_t));
    xTaskCreate(poll_task, "cloud_rx", 8192, NULL, 4, NULL);
    xTaskCreate(report_task, "cloud_tx", 6144, NULL, 3, NULL);
}
