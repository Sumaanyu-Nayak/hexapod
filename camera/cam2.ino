#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>

/* ========= WIFI ========= */
const char* ssid = "shatapadi";
const char* password = "shatapadi@123";

/* ========= AI THINKER PINS ========= */
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

/* ========= LED ========= */
#define LED_GPIO 4

WebServer server(80);

/* ========= CAMERA SETTINGS ========= */
void applyCameraSettings() {
  sensor_t* s = esp_camera_sensor_get();
  if (!s) return;

  s->set_framesize(s, FRAMESIZE_XGA);
  s->set_quality(s, 4);

  s->set_brightness(s, -2);
  s->set_contrast(s, 2);
  s->set_saturation(s, 2);

  s->set_whitebal(s, 1);
  s->set_awb_gain(s, 1);
  s->set_wb_mode(s, 0);

  s->set_exposure_ctrl(s, 1);
  s->set_gain_ctrl(s, 1);
  s->set_ae_level(s, 0);
  s->set_gainceiling(s, GAINCEILING_2X);

  s->set_lenc(s, 1);
  s->set_dcw(s, 1);

  s->set_hmirror(s, 1);
  s->set_vflip(s, 0);
}

/* ========= CORS HELPER ========= */
void addCORSHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "*");
}

/* ========= OPTIONS HANDLER ========= */
void handleOptions() {
  addCORSHeaders();
  server.send(204); // No Content
}

/* ========= STREAM ========= */
void handleStream() {
  WiFiClient client = server.client();

  client.print(
    "HTTP/1.1 200 OK\r\n"
    "Access-Control-Allow-Origin: *\r\n"
    "Content-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n"
  );

  while (client.connected()) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) continue;

    client.printf(
      "--frame\r\n"
      "Content-Type: image/jpeg\r\n"
      "Content-Length: %u\r\n\r\n",
      fb->len
    );
    client.write(fb->buf, fb->len);
    client.print("\r\n");

    esp_camera_fb_return(fb);

    /* 🔑 THIS IS THE MAGIC LINE */
    server.handleClient();   // allow /led while streaming

    delay(25);  // ~20–25 FPS safe
  }
}

/* ========= LED ========= */
void handleLED() {
  addCORSHeaders();
  if (!server.hasArg("value")) {
    server.send(400, "text/plain", "Missing value");
    return;
  }
  int v = constrain(server.arg("value").toInt(), 0, 255);
  analogWrite(LED_GPIO, v);
  server.send(200, "text/plain", "LED = " + String(v));
}

/* ========= SETUP ========= */
void setup() {
  Serial.begin(115200);

  pinMode(LED_GPIO, OUTPUT);
  analogWrite(LED_GPIO, 0);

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
  config.frame_size = FRAMESIZE_XGA;
  config.jpeg_quality = 4;
  config.fb_count = 2;

  esp_camera_init(&config);
  applyCameraSettings();

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) delay(500);

  Serial.println(WiFi.localIP());

  server.on("/stream", HTTP_GET, handleStream);
  server.on("/led", HTTP_GET, handleLED);
  
  // CORS preflight handlers
  server.on("/stream", HTTP_OPTIONS, handleOptions);
  server.on("/led", HTTP_OPTIONS, handleOptions);
  
  server.begin();
}

void loop() {
  server.handleClient();
}
