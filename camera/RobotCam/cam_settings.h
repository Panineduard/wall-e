// Saved camera picture settings + the /setup page.
// Shared by CamSetup and RobotCam: both use the same NVS namespace, so settings saved
// with CamSetup are picked up by RobotCam after re-flashing. Keep both copies identical.
#pragma once
#include <Preferences.h>
#include "esp_camera.h"
#include "esp_http_server.h"

#define CAMCFG_NS      "camcfg"
#define CAMCFG_VERSION 1

// Applies saved settings to the sensor. Returns false if nothing was saved yet.
inline bool camSettingsLoad() {
  sensor_t *s = esp_camera_sensor_get();
  if (!s) return false;
  Preferences p;
  if (!p.begin(CAMCFG_NS, true)) return false;
  bool have = p.getUChar("v", 0) == CAMCFG_VERSION;
  if (have) {
    s->set_framesize(s, (framesize_t)p.getUChar("fs", s->status.framesize));
    s->set_quality(s, p.getUChar("q", s->status.quality));
    s->set_brightness(s, p.getChar("br", s->status.brightness));
    s->set_contrast(s, p.getChar("co", s->status.contrast));
    s->set_saturation(s, p.getChar("sa", s->status.saturation));
    s->set_sharpness(s, p.getChar("sh", s->status.sharpness));
    s->set_special_effect(s, p.getUChar("fx", s->status.special_effect));
    s->set_wb_mode(s, p.getUChar("wbm", s->status.wb_mode));
    s->set_whitebal(s, p.getUChar("awb", s->status.awb));
    s->set_exposure_ctrl(s, p.getUChar("aec", s->status.aec));
    s->set_aec2(s, p.getUChar("aec2", s->status.aec2));
    s->set_ae_level(s, p.getChar("ael", s->status.ae_level));
    s->set_gain_ctrl(s, p.getUChar("agc", s->status.agc));
    s->set_gainceiling(s, (gainceiling_t)p.getUChar("gc", s->status.gainceiling));
    s->set_lenc(s, p.getUChar("lenc", s->status.lenc));
    s->set_hmirror(s, p.getUChar("hm", s->status.hmirror));
    s->set_vflip(s, p.getUChar("vf", s->status.vflip));
  }
  p.end();
  Serial.println(have ? "Camera settings loaded from flash" : "No saved camera settings, using defaults");
  return have;
}

inline bool camSettingsSave() {
  sensor_t *s = esp_camera_sensor_get();
  if (!s) return false;
  Preferences p;
  if (!p.begin(CAMCFG_NS, false)) return false;
  p.putUChar("fs", s->status.framesize);
  p.putUChar("q", s->status.quality);
  p.putChar("br", s->status.brightness);
  p.putChar("co", s->status.contrast);
  p.putChar("sa", s->status.saturation);
  p.putChar("sh", s->status.sharpness);
  p.putUChar("fx", s->status.special_effect);
  p.putUChar("wbm", s->status.wb_mode);
  p.putUChar("awb", s->status.awb);
  p.putUChar("aec", s->status.aec);
  p.putUChar("aec2", s->status.aec2);
  p.putChar("ael", s->status.ae_level);
  p.putUChar("agc", s->status.agc);
  p.putUChar("gc", s->status.gainceiling);
  p.putUChar("lenc", s->status.lenc);
  p.putUChar("hm", s->status.hmirror);
  p.putUChar("vf", s->status.vflip);
  p.putUChar("v", CAMCFG_VERSION);
  p.end();
  Serial.println("Camera settings saved");
  return true;
}

inline void camSettingsClear() {
  Preferences p;
  if (p.begin(CAMCFG_NS, false)) {
    p.clear();
    p.end();
  }
}

static const char CAMCFG_PAGE[] = R"HTML(<!doctype html><html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>WALL-E cam: налаштування</title>
<style>
:root{--bg:#f3f5f4;--fg:#1b2220;--muted:#5e6a65;--card:#fff;--line:#d6ddd9;--acc:#1f7a5a}
@media(prefers-color-scheme:dark){:root{--bg:#111513;--fg:#e2e8e5;--muted:#97a29c;--card:#1a201d;--line:#2b3430;--acc:#46c08f}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
main{max-width:680px;margin:0 auto;padding:20px 16px;display:flex;flex-direction:column;gap:14px}
h1{margin:0;font-size:1.4rem}p{margin:0;color:var(--muted)}
img{width:100%;border-radius:10px;background:#000;aspect-ratio:4/3;object-fit:contain}
.row{display:flex;flex-wrap:wrap;gap:10px}
a,button{flex:1 1 180px;padding:12px;border-radius:10px;border:1px solid var(--line);background:var(--card);
color:var(--fg);font:600 15px system-ui,sans-serif;text-align:center;text-decoration:none;cursor:pointer}
button.main{background:var(--acc);border-color:var(--acc);color:#fff}
#msg{min-height:1.5em;font-weight:600}
</style></head><body><main>
<h1>WALL-E cam: налаштування</h1>
<p>1. Відкрийте «Усі налаштування» і підберіть роздільність, якість, поворот і яскравість.
2. Поверніться сюди і натисніть «Зберегти». Камера застосовуватиме їх після кожного ввімкнення.</p>
<img id="v" alt="Відео з камери">
<div class="row">
<a href="/" target="_blank">Усі налаштування</a>
<button class="main" onclick="go('/setup/save')">Зберегти</button>
<button onclick="go('/setup/reset')">Скинути до заводських</button>
</div>
<div id="msg"></div>
<p>Відео: <b id="url"></b></p>
</main><script>
var u='http://'+location.hostname+':81/stream';
document.getElementById('v').src=u;document.getElementById('url').textContent=u;
function go(p){fetch(p).then(function(r){return r.text()}).then(function(t){document.getElementById('msg').textContent=t})
.catch(function(){document.getElementById('msg').textContent='Немає зв\'язку з камерою'})}
</script></body></html>)HTML";

static esp_err_t camcfg_page_handler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  return httpd_resp_send(req, CAMCFG_PAGE, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t camcfg_save_handler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/plain; charset=utf-8");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  const char *msg = camSettingsSave() ? "Збережено. Камера застосовуватиме ці налаштування після ввімкнення."
                                      : "Не вдалося зберегти: камера не готова.";
  return httpd_resp_send(req, msg, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t camcfg_reset_handler(httpd_req_t *req) {
  camSettingsClear();
  httpd_resp_set_type(req, "text/plain; charset=utf-8");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  return httpd_resp_send(req, "Збережені налаштування видалено. Після перезапуску будуть заводські.", HTTPD_RESP_USE_STRLEN);
}

inline void camSettingsRegister(httpd_handle_t h) {
  if (!h) return;
  httpd_uri_t page = {.uri = "/setup", .method = HTTP_GET, .handler = camcfg_page_handler, .user_ctx = NULL};
  httpd_uri_t save = {.uri = "/setup/save", .method = HTTP_GET, .handler = camcfg_save_handler, .user_ctx = NULL};
  httpd_uri_t reset = {.uri = "/setup/reset", .method = HTTP_GET, .handler = camcfg_reset_handler, .user_ctx = NULL};
  httpd_register_uri_handler(h, &page);
  httpd_register_uri_handler(h, &save);
  httpd_register_uri_handler(h, &reset);
}
