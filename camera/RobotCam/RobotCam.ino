// RobotCam: ESP32-CAM (AI-Thinker) as WALL-E's camera. Firmware for the camera
// mounted in the robot. To set the camera up on the bench, without the robot, use
// ../CamSetup instead; picture settings saved there are used here too.
//
// The robot (ESP32-S3) is in charge. It talks to the camera over a UART link and
// decides when the camera streams. Wi-Fi comes from the robot too: the camera asks
// for it ("WIFI?") and the robot answers with the network it is on, so both end up on
// the same Wi-Fi and the robot's web page can show the video. Without a robot, the camera falls back to its own setup network
// "WALL-E-cam" (password: SETUP_AP_PASS in secrets.h) with a captive setup page.
// The camera has no display of its own: the robot shows its state on WALL-E's OLED.
//
// Wiring (3 wires, both boards are 3.3 V logic; power the camera from the robot's 5 V):
//   WALL-E GPIO6  (TX) -> ESP32-CAM IO13 (RX)
//   WALL-E GPIO16 (RX) <- ESP32-CAM IO2  (TX)
//   GND               -- GND
//
// UART protocol, 115200 8N1, one command per line ('\n'):
//   robot -> camera:  PING | CAM ON | CAM OFF | FLASH <0..255> | WIFI RESET
//                     WIFI <ssid>\t<password>    (answer to WIFI?, or any time to switch network)
//                     NOWIFI                     (answer to WIFI?: the robot has no Wi-Fi itself)
//   camera -> robot:  HELLO walle-cam             (after boot and on PING)
//                     WIFI?                      (asks for the robot's network: at boot, then every
//                                                 3 s while off Wi-Fi; after NOWIFI every 15 s)
//                     READY <ip>                 (Wi-Fi up, video at http://<ip>:81/stream)
//                     SETUP <ap-ssid>            (no Wi-Fi: setup network is open)
//                     NOWIFI                     (connecting / lost)
//                     CAM ON | CAM OFF           (camera state, after every change and on PING)
//                     LIVE | IDLE                (a browser is / is not watching the stream)
//                     ERR <text>
//
// HTTP (once on Wi-Fi):  /  camera settings UI,  :81/stream  MJPEG,  /capture  JPEG,
//                        /setup  save picture settings,  /robotcam  JSON info,
//                        /wifi-reset?confirm=1
//
// Board: "AI Thinker ESP32-CAM" (FQBN esp32:esp32:esp32cam). Flashing on the MB shield:
// hold IO0+RST, plug USB in, release RST, keep IO0 held until "Writing at" appears.

#include "esp_camera.h"
#include <WiFi.h>
#include <WiFiManager.h>
#include <ESPmDNS.h>
#include "esp_http_server.h"
#include "board_config.h"
#include "cam_settings.h"

// ── settings ──────────────────────────────────────────────────────────────────
#define CAM_NAME        "walle-cam"       // mDNS name -> http://walle-cam.local
#define SETUP_AP_SSID   "WALL-E-cam"  // opened when no Wi-Fi connects
#if __has_include("secrets.h")
#include "secrets.h"            // local, not in git: copy secrets.example.h
#endif
#ifndef SETUP_AP_PASS
#error "Copy secrets.example.h to secrets.h and set SETUP_AP_PASS"
#endif
#define SETUP_AFTER_MS  20000             // try Wi-Fi this long before opening the setup network
#define ASK_WIFI_MS     3000              // off Wi-Fi: ask the robot for its network this often
#define ASK_WAIT_MS     15000             // after an answer: give it this long before asking again

#define LINK_RX         13                // from WALL-E GPIO6
#define LINK_TX         2                 // to WALL-E GPIO16
#define LINK_BAUD       115200

#define START_ENABLED   true              // camera state at power-up (the robot overrides it)
#define START_FRAMESIZE FRAMESIZE_VGA     // defaults until settings are saved via /setup
#define START_QUALITY   12

#define RED_LED         33                // on the back of the board, LOW = on

// ── globals ───────────────────────────────────────────────────────────────────
HardwareSerial robotLink(1);
WiFiManager wm;

bool cameraOk = false;        // sensor initialised
String camErr = "";          // why it did not: esp_err code + PSRAM, sent to the robot
bool serversUp = false;       // HTTP servers started (once, after the first Wi-Fi connect)
bool portalOn = false;        // setup network open
bool robotSeen = false;       // the robot has talked to us since boot
unsigned long wifiStart = 0;  // when the current connect attempt began
unsigned long lastAsk = 0;    // when WIFI? was last sent
unsigned long lastAnswer = 0; // when the robot last answered it (WIFI ... or NOWIFI); 0 = never

void startCameraServer();
void setupLedFlash();
void setFlash(int duty);
extern httpd_handle_t camera_httpd;   // app_httpd.cpp
extern bool isStreaming;              // app_httpd.cpp: a browser has /stream open
extern volatile bool cameraEnabled;   // app_httpd.cpp: /stream and /capture allowed

// ── link to the robot ─────────────────────────────────────────────────────────
void send(const String &line) {
  robotLink.print(line);
  robotLink.print('\n');
  Serial.println("[LINK>] " + line);
}

void sendWifiState() {
  if (WiFi.status() == WL_CONNECTED) send("READY " + WiFi.localIP().toString());
  else if (portalOn) send("SETUP " SETUP_AP_SSID);
  else send("NOWIFI");
}

void askWifi() {
  send("WIFI?");
  lastAsk = millis();
}

void sendCamState() {
  if (!cameraOk) send("ERR camera init failed " + camErr);
  send(cameraEnabled ? "CAM ON" : "CAM OFF");
}

void setCamera(bool on) {
  if (on && !cameraOk) {
    send("ERR camera init failed " + camErr);
    return;
  }
  cameraEnabled = on;  // an open stream ends after its current frame
  if (!on) setFlash(0);
  sendCamState();
}

void joinWifi(const String &ssid, const String &pass) {
  if (WiFi.status() == WL_CONNECTED && WiFi.SSID() == ssid) {
    sendWifiState();  // already there
    return;
  }
  Serial.printf("Joining \"%s\" (from robot)\n", ssid.c_str());
  if (portalOn) {
    wm.stopConfigPortal();
    portalOn = false;
  }
  WiFi.mode(WIFI_STA);
  WiFi.persistent(true);  // keep it for the next boot
  WiFi.begin(ssid.c_str(), pass.c_str());
  wifiStart = millis();
  send("NOWIFI");
}

void handleLine(String line) {
  line.trim();
  if (!line.length()) return;
  robotSeen = true;
  Serial.println("[LINK<] " + (line.startsWith("WIFI ") && line != "WIFI RESET" ? String("WIFI ...") : line));
  if (line == "NOWIFI" || (line.startsWith("WIFI ") && line != "WIFI RESET")) lastAnswer = millis();

  if (line == "PING") {
    send("HELLO " CAM_NAME);
    sendWifiState();
    sendCamState();
    send(isStreaming ? "LIVE" : "IDLE");
  } else if (line == "CAM ON") {
    setCamera(true);
  } else if (line == "CAM OFF") {
    setCamera(false);
  } else if (line.startsWith("FLASH ")) {
    setFlash(line.substring(6).toInt());
  } else if (line == "WIFI RESET") {
    send("NOWIFI");
    wm.resetSettings();
    delay(300);
    ESP.restart();
  } else if (line == "NOWIFI") {
    Serial.println("Robot has no Wi-Fi yet: keep trying the saved network");
  } else if (line.startsWith("WIFI ")) {
    String rest = line.substring(5);
    int tab = rest.indexOf('\t');
    String ssid = tab < 0 ? rest : rest.substring(0, tab);
    String pass = tab < 0 ? "" : rest.substring(tab + 1);
    if (ssid.length()) joinWifi(ssid, pass);
  } else {
    send("ERR unknown command: " + line);
  }
}

void pollLink() {
  static String buf;
  while (robotLink.available()) {
    char c = robotLink.read();
    if (c == '\n' || c == '\r') {
      if (buf.length()) handleLine(buf);
      buf = "";
    } else if (buf.length() < 200) {
      buf += c;
    }
  }
}

// ── camera ────────────────────────────────────────────────────────────────────
// While the sensor starts, the ESP-IDF log (the real reason of a failure) is copied here,
// then sent to the robot as LOG lines: the USB serial of the ESP32-CAM-MB is not always readable.
static String initLog;
static vprintf_like_t oldLog = nullptr;
static int captureLog(const char *fmt, va_list args) {
  char line[160];
  va_list copy;
  va_copy(copy, args);
  vsnprintf(line, sizeof(line), fmt, copy);
  va_end(copy);
  if (initLog.length() < 1200) initLog += line;
  return oldLog ? oldLog(fmt, args) : vprintf(fmt, args);
}

void sendInitLog() {
  int start = 0;
  while (start < (int)initLog.length()) {
    int nl = initLog.indexOf('\n', start);
    if (nl < 0) nl = initLog.length();
    String l = initLog.substring(start, nl);
    l.trim();
    if (l.length()) send("LOG " + l);
    start = nl + 1;
  }
}

bool initCameraAt(int xclkHz);
bool initCamera() {
  initLog = "";
  oldLog = esp_log_set_vprintf(captureLog);
  bool ok = initCameraAt(20000000);
  if (!ok) {
    esp_camera_deinit();
    delay(100);
    Serial.println("Retrying the camera at 10 MHz XCLK");
    ok = initCameraAt(10000000);
  }
  esp_log_set_vprintf(oldLog);
  if (!ok) sendInitLog();
  return ok;
}

bool initCameraAt(int xclkHz) {
  camera_config_t config = {};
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
  config.xclk_freq_hz = xclkHz;
  config.pixel_format = PIXFORMAT_JPEG;
  // Buffers are sized for the largest picture, so any resolution saved via /setup fits.
  config.frame_size = psramFound() ? FRAMESIZE_UXGA : FRAMESIZE_SVGA;
  config.jpeg_quality = 10;
  if (psramFound()) {
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;  // newest frame: less lag while driving
  } else {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count = 1;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  }
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    camErr = String("0x") + String((unsigned)err, HEX) + (psramFound() ? " psram" : " no-psram");
    return false;
  }
  sensor_t *s = esp_camera_sensor_get();
  s->set_framesize(s, psramFound() ? START_FRAMESIZE : FRAMESIZE_QVGA);
  s->set_quality(s, START_QUALITY);
  camSettingsLoad();  // saved picture settings override the defaults above
  return true;
}

// ── extra HTTP endpoints ──────────────────────────────────────────────────────
static esp_err_t info_handler(httpd_req_t *req) {
  char json[220];
  snprintf(json, sizeof(json),
           "{\"name\":\"%s\",\"ip\":\"%s\",\"rssi\":%d,\"uptime_s\":%lu,\"camera\":%s,\"enabled\":%s,\"streaming\":%s,\"robot\":%s}",
           CAM_NAME, WiFi.localIP().toString().c_str(), WiFi.RSSI(), millis() / 1000, cameraOk ? "true" : "false",
           cameraEnabled ? "true" : "false", isStreaming ? "true" : "false", robotSeen ? "true" : "false");
  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  return httpd_resp_send(req, json, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t wifi_reset_handler(httpd_req_t *req) {
  char query[32] = {0}, val[4] = {0};
  bool confirmed = httpd_req_get_url_query_str(req, query, sizeof(query)) == ESP_OK &&
                   httpd_query_key_value(query, "confirm", val, sizeof(val)) == ESP_OK && strcmp(val, "1") == 0;
  httpd_resp_set_type(req, "text/plain; charset=utf-8");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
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

void startServers() {
  if (cameraOk) startCameraServer();
  if (camera_httpd) {
    httpd_uri_t info = {.uri = "/robotcam", .method = HTTP_GET, .handler = info_handler, .user_ctx = NULL};
    httpd_uri_t reset = {.uri = "/wifi-reset", .method = HTTP_GET, .handler = wifi_reset_handler, .user_ctx = NULL};
    httpd_register_uri_handler(camera_httpd, &info);
    httpd_register_uri_handler(camera_httpd, &reset);
    camSettingsRegister(camera_httpd);
  }
  if (MDNS.begin(CAM_NAME)) MDNS.addService("http", "tcp", 80);
  serversUp = true;
}

void openSetupPortal() {
  Serial.printf("No Wi-Fi: setup network \"%s\" / \"%s\", page http://192.168.4.1\n", SETUP_AP_SSID, SETUP_AP_PASS);
  wm.startConfigPortal(SETUP_AP_SSID, SETUP_AP_PASS);  // non-blocking: wm.process() in loop()
  portalOn = true;
  sendWifiState();
}

void startWifi() {
  wm.setConfigPortalBlocking(false);
  wm.setHostname(CAM_NAME);
  wm.setTitle("WALL-E cam");
  wm.setConnectTimeout(15);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(CAM_NAME);
  WiFi.begin();  // saved network, if any
  wifiStart = millis();
  send("NOWIFI");
}

// ── setup / loop ──────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  Serial.println("\nRobotCam starting");
  robotLink.begin(LINK_BAUD, SERIAL_8N1, LINK_RX, LINK_TX);
  pinMode(RED_LED, OUTPUT);
  digitalWrite(RED_LED, LOW);  // on while starting
  send("HELLO " CAM_NAME);


  cameraOk = initCamera();
  cameraEnabled = cameraOk && START_ENABLED;
#if defined(LED_GPIO_NUM)
  setupLedFlash();
#endif
  sendCamState();

  startWifi();
  askWifi();  // the robot's network wins over the saved one
}

void loop() {
  static wl_status_t lastWifi = WL_IDLE_STATUS;
  static bool lastLive = false;
  pollLink();  // may restart the Wi-Fi timer (joinWifi): read the clock after it
  if (portalOn) wm.process();
  unsigned long now = millis();

  wl_status_t st = WiFi.status();
  if (st == WL_CONNECTED && lastWifi != WL_CONNECTED) {
    if (portalOn) {
      wm.stopConfigPortal();
      portalOn = false;
    }
    WiFi.setSleep(false);  // lower latency for the stream
    WiFi.setAutoReconnect(true);
    if (!serversUp) startServers();
    Serial.printf("Wi-Fi \"%s\", IP %s, stream http://%s:81/stream\n", WiFi.SSID().c_str(),
                  WiFi.localIP().toString().c_str(), WiFi.localIP().toString().c_str());
    sendWifiState();
  } else if (st != WL_CONNECTED && lastWifi == WL_CONNECTED) {
    wifiStart = now;
    sendWifiState();
  }
  lastWifi = st;

  // Off Wi-Fi: keep asking the robot for its network (slower once it has answered).
  if (st != WL_CONNECTED && now - lastAsk >= ASK_WIFI_MS &&
      (lastAnswer == 0 || now - lastAnswer >= ASK_WAIT_MS)) askWifi();

  // No Wi-Fi for a while and the robot has not handed us a network: open setup.
  if (st != WL_CONNECTED && !portalOn && now - wifiStart > SETUP_AFTER_MS) openSetupPortal();

  if (isStreaming != lastLive) {
    lastLive = isStreaming;
    send(isStreaming ? "LIVE" : "IDLE");
  }

  // Red LED: solid = no Wi-Fi, blinking = setup network open, off = on Wi-Fi.
  digitalWrite(RED_LED, st == WL_CONNECTED ? HIGH : portalOn ? ((now / 500) % 2 ? LOW : HIGH) : LOW);
  delay(5);
}
