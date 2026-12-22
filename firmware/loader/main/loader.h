// Shared state and entry points for the Stimulus Loader firmware.
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

// ---- main.c: the card-writing queue ----
typedef enum { JOB_IMAGE, JOB_CLEAR, JOB_TEST } job_t;

// Buffer that a new card image is written into before calling loader_start_job(JOB_IMAGE).
// Only touch it while loader_busy() is false.
uint8_t *loader_upload_buf(void);
bool loader_busy(void);
// Starts writing a card. Returns false if a load is already running.
bool loader_start_job(job_t job, const char *label);
// Result of the last load: milliseconds, or -1 if none yet; and whether it succeeded.
int loader_last_ms(void);
bool loader_last_ok(void);
int loader_loads(void);
// Pairing code that the web app uses to reach this loader, e.g. "k7m2q9xd".
const char *loader_code(void);

// ---- net.c: Wi-Fi ----
void net_start(void);
// Saves home Wi-Fi details and restarts the loader to use them.
void net_save_wifi(const char *ssid, const char *pass);
// Home Wi-Fi address as text, or "" when not connected.
const char *net_sta_ip(void);
const char *net_sta_ssid(void);
bool net_wait_connected(int timeout_ms);
// Writes a JSON array of nearby network names into out. Returns bytes written.
size_t net_scan_json(char *out, size_t len);

// ---- cloud.c: jobs from the web app via Supabase, status via ntfy.sh ----
void cloud_start(void);
// Publishes a status update for the web app (called by the card queue).
void cloud_report(const char *state, const char *label, int ms);
bool cloud_connected(void);
