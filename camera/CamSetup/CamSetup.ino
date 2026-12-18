// CamSetup: standalone ESP32-CAM (AI-Thinker) firmware for setting the camera up on
// the bench, without the robot. Nothing else needs to be wired: USB power is enough.
//
// What it does:
// 1. Wi-Fi setup without re-flashing. If no saved network connects, the camera opens
//    its own network "WALL-E-cam" (password: SETUP_AP_PASS in secrets.h). Join it from a phone: the
//    setup page opens by itself (or go to http://192.168.4.1), pick your Wi-Fi, type the
//    password. The camera remembers it.
// 2. Prints its address to Serial Monitor (115200): "Camera ready: http://192.168.x.x".
//    Also reachable as http://walle-cam.local on computers that support mDNS.
// 3. Picture settings: open http://<ip>/setup, tune the picture in "Усі налаштування",
//    press "Зберегти". The settings live in the camera's flash and are used by RobotCam
//    (the in-robot firmware) as well.
//
// Endpoints:  /  full settings UI,  /setup  save settings,  :81/stream  MJPEG video,
//             /capture  one JPEG,  /wifi-reset?confirm=1  forget Wi-Fi
// IO0 is the camera's clock pin, so it is never used as a button here.
// Red LED on the back: solid = connecting, blinking = setup network open, off = on Wi-Fi.
//
// Board: "AI Thinker ESP32-CAM" (FQBN esp32:esp32:esp32cam). Flashing on the MB shield:
// hold IO0+RST, plug USB in, release RST, keep IO0 held until "Writing at" appears,
// then press RST to start the sketch.

#include "esp_camera.h"
#include <WiFi.h>
#include <WiFiManager.h>
#include <ESPmDNS.h>
#include "esp_http_server.h"
#include "board_config.h"
#include "cam_settings.h"

#define CAM_NAME        "walle-cam"
#define SETUP_AP_SSID   "WALL-E-cam"
#if __has_include("secrets.h")
#include "secrets.h"            // local, not in git: copy secrets.example.h
#endif
#ifndef SETUP_AP_PASS
#error "Copy secrets.example.h to secrets.h and set SETUP_AP_PASS"
#endif
#define START_FRAMESIZE FRAMESIZE_VGA     // defaults until settings are saved via /setup
#define START_QUALITY   12
#define RED_LED         33                // LOW = on

WiFiManager wm;
bool cameraOk = false;

void startCameraServer();
void setupLedFlash();
extern httpd_handle_t camera_httpd;  // app_httpd.cpp

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  // Buffers are sized for the largest picture, so any resolution chosen in the UI fits.
  config.frame_size = psramFound() ? FRAMESIZE_UXGA : FRAMESIZE_SVGA;
  config.jpeg_quality = 10;
  if (psramFound()) {
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;
  } else {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count = 1;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  }
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x (check the ribbon cable)\n", err);
    return false;
  }
  sensor_t *s = esp_camera_sensor_get();
  s->set_framesize(s, psramFound() ? START_FRAMESIZE : FRAMESIZE_QVGA);
  s->set_quality(s, START_QUALITY);
  camSettingsLoad();
  return true;
}

static esp_err_t wifi_reset_handler(httpd_req_t *req) {
  char query[32] = {0}, val[4] = {0};
  bool confirmed = httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK &&
                   httpd_query_key_value(query, "confirm", val, sizeof(val)) == ESP_OK && strcmp(val, "1") == 0;
  httpd_resp_set_type(req, "text/plain; charset=utf-8");
  if (!confirmed) {
    return httpd_resp_send(req, "Add ?confirm=1 to forget Wi-Fi and reboot into setup mode.", HTTPD_RESP_USE_STRLEN);
  }
  httpd_resp_send(req, "Wi-Fi forgotten. Rebooting into setup mode (" SETUP_AP_SSID ").", HTTPD_RESP_USE_STRLEN);
  delay(500);
  wm.resetSettings();
  delay(300);
  ESP.restart();
  return ESP_OK;
}

void onPortal(WiFiManager *) {
  Serial.printf("No Wi-Fi. Join network \"%s\" (password \"%s\") and open http://192.168.4.1\n", SETUP_AP_SSID,
                SETUP_AP_PASS);
}

void setup() {
  Serial.begin(115200);
  Serial.println("\nCamSetup starting");
  pinMode(RED_LED, OUTPUT);
  digitalWrite(RED_LED, LOW);


  cameraOk = initCamera();
#if defined(LED_GPIO_NUM)
  setupLedFlash();
#endif

  wm.setHostname(CAM_NAME);
  wm.setTitle("WALL-E cam");
  wm.setConnectTimeout(15);
  wm.setAPCallback(onPortal);
  wm.setConfigPortalBlocking(false);
  if (!wm.autoConnect(SETUP_AP_SSID, SETUP_AP_PASS)) {
    Serial.println("Setup network is open, waiting for Wi-Fi settings...");
    while (WiFi.status() != WL_CONNECTED) {
      wm.process();
      digitalWrite(RED_LED, (millis() / 500) % 2 ? LOW : HIGH);  // blink while in setup
      delay(10);
    }
    wm.stopConfigPortal();
  }
  WiFi.setSleep(false);
  WiFi.setAutoReconnect(true);
  digitalWrite(RED_LED, HIGH);

  if (cameraOk) startCameraServer();
  if (camera_httpd) {
    httpd_uri_t reset = {.uri = "/wifi-reset", .method = HTTP_GET, .handler = wifi_reset_handler, .user_ctx = NULL};
    httpd_register_uri_handler(camera_httpd, &reset);
    camSettingsRegister(camera_httpd);
  }
  if (MDNS.begin(CAM_NAME)) MDNS.addService("http", "tcp", 80);

  String ip = WiFi.localIP().toString();
  Serial.printf("Wi-Fi \"%s\"\n", WiFi.SSID().c_str());
  Serial.println("Camera ready: http://" + ip);
  Serial.println("  picture settings: http://" + ip + "/setup");
  Serial.println("  video:            http://" + ip + ":81/stream");
  Serial.println("  also:             http://" CAM_NAME ".local");
  if (!cameraOk) Serial.println("CAMERA ERROR: video is unavailable, check the ribbon cable");
}

void loop() {
  static unsigned long last = 0;
  if (millis() - last > 30000) {
    last = millis();
    Serial.printf("alive: http://%s  RSSI %d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
  }
  digitalWrite(RED_LED, WiFi.status() == WL_CONNECTED ? HIGH : LOW);
  delay(50);
}
