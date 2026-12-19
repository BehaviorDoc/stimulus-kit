idf_component_register(SRCS "main.c" "net.c" "cloud.c" "epd_3in6e.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp_driver_spi esp_driver_gpio esp_wifi esp_netif esp_event esp_http_server
                                esp_http_client esp-tls mbedtls json nvs_flash esp_timer
                       EMBED_TXTFILES "index.html")
