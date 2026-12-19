// Wi-Fi for the Stimulus Loader.
// The loader always runs its own network (StimulusLoader, page at 192.168.10.1) for
// setup, and also joins a home or hotspot network when one is saved. Saved details
// (from the setup page) win over the build-time defaults in menuconfig.
#include <stdio.h>
#include <string.h>
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "nvs.h"
#include "sdkconfig.h"

#include "loader.h"

static const char *TAG = "net";
static EventGroupHandle_t s_events;
#define CONNECTED_BIT BIT0
static char s_sta_ip[16] = "";
static char s_sta_ssid[33] = "";
static bool s_use_sta;

const char *net_sta_ip(void) { return s_sta_ip; }
const char *net_sta_ssid(void) { return s_sta_ssid; }

bool net_wait_connected(int timeout_ms)
{
    if (!s_use_sta) {
        vTaskDelay(pdMS_TO_TICKS(timeout_ms));
        return false;
    }
    return xEventGroupWaitBits(s_events, CONNECTED_BIT, pdFALSE, pdTRUE, pdMS_TO_TICKS(timeout_ms)) & CONNECTED_BIT;
}

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *d = (wifi_event_sta_disconnected_t *)data;
        if (s_sta_ip[0]) ESP_LOGW(TAG, "lost \"%s\" (reason %d), retrying", s_sta_ssid, d->reason);
        s_sta_ip[0] = 0;
        xEventGroupClearBits(s_events, CONNECTED_BIT);
        vTaskDelay(pdMS_TO_TICKS(2000));
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *e = (ip_event_got_ip_t *)data;
        snprintf(s_sta_ip, sizeof(s_sta_ip), IPSTR, IP2STR(&e->ip_info.ip));
        xEventGroupSetBits(s_events, CONNECTED_BIT);
        ESP_LOGI(TAG, "on \"%s\": loader page at http://%s/", s_sta_ssid, s_sta_ip);
    }
}

static void read_saved(char *ssid, size_t ssid_len, char *pass, size_t pass_len)
{
    strlcpy(ssid, CONFIG_LOADER_STA_SSID, ssid_len);
    strlcpy(pass, CONFIG_LOADER_STA_PASS, pass_len);
    nvs_handle_t h;
    if (nvs_open("wifi", NVS_READONLY, &h) != ESP_OK) return;
    char s[33];
    size_t len = sizeof(s);
    if (nvs_get_str(h, "ssid", s, &len) == ESP_OK && s[0]) {
        strlcpy(ssid, s, ssid_len);
        len = pass_len;
        if (nvs_get_str(h, "pass", pass, &len) != ESP_OK) pass[0] = 0;
    }
    nvs_close(h);
}

void net_save_wifi(const char *ssid, const char *pass)
{
    nvs_handle_t h;
    if (nvs_open("wifi", NVS_READWRITE, &h) == ESP_OK) {
        nvs_set_str(h, "ssid", ssid);
        nvs_set_str(h, "pass", pass);
        nvs_commit(h);
        nvs_close(h);
    }
    ESP_LOGI(TAG, "saved Wi-Fi \"%s\", restarting", ssid);
    esp_restart();
}

size_t net_scan_json(char *out, size_t len)
{
    wifi_scan_config_t sc = {.show_hidden = false};
    uint16_t n = 20;
    wifi_ap_record_t recs[20];
    size_t o = snprintf(out, len, "[");
    if (esp_wifi_scan_start(&sc, true) == ESP_OK && esp_wifi_scan_get_ap_records(&n, recs) == ESP_OK) {
        for (int i = 0; i < n && o + 40 < len; i++) {
            const char *s = (const char *)recs[i].ssid;
            if (!s[0]) continue;
            bool dup = false;
            for (int j = 0; j < i; j++) dup |= strcmp(s, (const char *)recs[j].ssid) == 0;
            if (dup) continue;
            o += snprintf(out + o, len - o, "%s\"", o > 1 ? "," : "");
            for (; *s && o + 4 < len; s++) {
                if (*s == '"' || *s == '\\') out[o++] = '\\';
                if ((unsigned char)*s >= 0x20) out[o++] = *s;
            }
            o += snprintf(out + o, len - o, "\"");
        }
    }
    o += snprintf(out + o, len - o, "]");
    return o;
}

void net_start(void)
{
    s_events = xEventGroupCreate();
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    // The loader's own network uses 192.168.10.x so it never overlaps a home
    // network on 192.168.4.x (the ESP-IDF default), which breaks routing.
    esp_netif_t *ap_if = esp_netif_create_default_wifi_ap();
    esp_netif_ip_info_t ap_ip = {0};
    ap_ip.ip.addr = ESP_IP4TOADDR(192, 168, 10, 1);
    ap_ip.gw.addr = ESP_IP4TOADDR(192, 168, 10, 1);
    ap_ip.netmask.addr = ESP_IP4TOADDR(255, 255, 255, 0);
    esp_netif_dhcps_stop(ap_if);
    ESP_ERROR_CHECK(esp_netif_set_ip_info(ap_if, &ap_ip));
    esp_netif_dhcps_start(ap_if);
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));

    char pass[65];
    read_saved(s_sta_ssid, sizeof(s_sta_ssid), pass, sizeof(pass));
    s_use_sta = s_sta_ssid[0] != 0;
    // Station mode is always on so the setup page can scan for networks.
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));

    wifi_config_t ap = {0};
    strlcpy((char *)ap.ap.ssid, CONFIG_LOADER_AP_SSID, sizeof(ap.ap.ssid));
    strlcpy((char *)ap.ap.password, CONFIG_LOADER_AP_PASS, sizeof(ap.ap.password));
    ap.ap.ssid_len = strlen(CONFIG_LOADER_AP_SSID);
    ap.ap.max_connection = 4;
    ap.ap.channel = 6;
    ap.ap.authmode = strlen(CONFIG_LOADER_AP_PASS) >= 8 ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &ap));

    wifi_config_t sta = {0};
    strlcpy((char *)sta.sta.ssid, s_sta_ssid, sizeof(sta.sta.ssid));
    strlcpy((char *)sta.sta.password, pass, sizeof(sta.sta.password));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &sta));
    if (!s_use_sta) {
        // Nothing to join: don't let STA_START trigger connect attempts.
        esp_event_handler_unregister(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event);
    }
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_LOGI(TAG, "setup: join Wi-Fi \"%s\" (password \"%s\") and open http://192.168.10.1/",
             CONFIG_LOADER_AP_SSID, CONFIG_LOADER_AP_PASS);
    if (s_use_sta) ESP_LOGI(TAG, "joining \"%s\"", s_sta_ssid);
    else ESP_LOGI(TAG, "no home Wi-Fi saved yet: use the setup page");
}
