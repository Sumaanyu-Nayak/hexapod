/*
  ESP32-CAM MJPEG stream (non-blocking) + LED intensity endpoint
  - Streams MJPEG at /stream (non-blocking: streaming handled in separate task)
  - Control LED brightness at /led?value=0..255
  - Status at /status
  - Legacy-safe camera settings (XGA, quality 4, brightness/contrast/saturation etc.)

  Board: AI Thinker ESP32-CAM
*/

#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>

// ---------------- WiFi ----------------
const char* ssid = "shatapadi";
const char* password = "shatapadi@123";

// ---------------- Pins (AI Thinker) ----------------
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

// ---------------- LED (flash) ----------------
// We'll use software PWM (pwmTask) so this sketch does not rely on ledcSetup()/ledcAttachPin()
#define LED_GPIO 4

// ---------------- HTTP server ----------------
WebServer server(80);

// ---------------- Streaming state ----------------
volatile bool streaming = false;        // true when a client has requested /stream and is active
WiFiClient streamClient;                // the client to stream to (single-client approach)
const size_t STREAM_TASK_STACK = 12 * 1024; // stack for stream task (12 KB)

// ---------------- LED PWM state ----------------
volatile uint8_t ledDuty = 0;  // 0..255
const int PWM_PERIOD_MS = 5;   // period ~200Hz (5 ms). Adjust if needed.
const size_t PWM_TASK_STACK = 2048;

// Forward declarations
void handleStream();
void handleStopStream();
void handleLED();
void handleStatus();
void applyCameraSettings();
void initCamera();
void ensureWiFi();
void streamTask(void* pvParameters);
void pwmTask(void* pvParameters);

// ---------------- CORS helper ----------------
void addCORSHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "*");
}

// ---------------- OPTIONS handler (CORS preflight) ----------------
void handleOptions() {
  addCORSHeaders();
  server.send(204); // No Content
}

// ---------------- Stream handler (non-blocking) ----------------
void handleStream() {
  // If already streaming to someone, return 503 (simple single-client protection)
  if (streaming && streamClient && streamClient.connected()) {
    addCORSHeaders();
    server.send(503, "text/plain", "Already streaming to another client");
    return;
  }

  // Grab the server client (copy)
  streamClient = server.client();

  // Send the MJPEG headers immediately with CORS
  String header =
    "HTTP/1.1 200 OK\r\n"
    "Access-Control-Allow-Origin: *\r\n"
    "Cache-Control: no-cache\r\n"
    "Pragma: no-cache\r\n"
    "Connection: close\r\n"
    "Content-Type: multipart/x-mixed-replace; boundary=frame\r\n\r\n";
  streamClient.print(header);

  // Mark streaming active; streamTask will now pick it up
  streaming = true;

  // Return HTTP response quickly so server remains responsive
  // Note: do NOT call server.send() here because we already started the raw response with streamClient
}

// Optional endpoint to stop stream (useful for debugging)
void handleStopStream() {
  if (streaming) {
    if (streamClient) {
      streamClient.stop();
    }
    streaming = false;
  }
  addCORSHeaders();
  server.send(200, "text/plain", "stopped");
}

// ---------------- LED handler ----------------
void handleLED() {
  addCORSHeaders();
  if (!server.hasArg("value")) {
    server.send(400, "text/plain", "Missing 'value' param (0-255)");
    return;
  }
  int v = server.arg("value").toInt();
  v = constrain(v, 0, 255);
  ledDuty = (uint8_t)v;
  server.send(200, "text/plain", String("LED set to ") + v);
}

// ---------------- Status ----------------
void handleStatus() {
  addCORSHeaders();
  String json = "{";
  json += "\"status\":\"ok\",";
  json += "\"ip\":\"" + WiFi.localIP().toString() + "\",";
  json += "\"streaming\":\"" + String(streaming ? "yes" : "no") + "\"";
  json += "}";
  server.send(200, "application/json", json);
}

// ---------------- Camera settings (legacy-safe) ----------------
void applyCameraSettings() {
  sensor_t* s = esp_camera_sensor_get();
  if (!s) return;

  // Resolution & JPEG quality
  s->set_framesize(s, FRAMESIZE_XGA);
  s->set_quality(s, 4); // lower => better JPG quality

  // Basic image tuning (from your screenshot)
  s->set_brightness(s, -2); // -2..2
  s->set_contrast(s, 2);    // -2..2
  s->set_saturation(s, 2);  // -2..2
  s->set_special_effect(s, 0);

  // White balance
  s->set_whitebal(s, 1);
  s->set_awb_gain(s, 1);
  s->set_wb_mode(s, 0);

  // Exposure / gain - use older API names if new ones are missing
  // prefer functions that exist in old and new cores:
  // set_exposure_ctrl / set_gain_ctrl / set_ae_level
  #if defined(CONFIG_IDF_TARGET_ESP32) || defined(ESP32)
    // Many cores have these older names
    s->set_exposure_ctrl(s, 1); // enable auto exposure (legacy name)
    s->set_gain_ctrl(s, 1);     // enable auto gain (legacy name)
  #else
    // Fallback - try AE/AGC control where available
    if (s->set_aec_ctrl) s->set_aec_ctrl(s, 1);
    if (s->set_agc_ctrl) s->set_agc_ctrl(s, 1);
  #endif
  // AE level (center)
  if (s->set_ae_level) s->set_ae_level(s, 0);

  // Gain ceiling
  s->set_gainceiling(s, GAINCEILING_2X);

  // Corrections & orientation
  s->set_bpc(s, 0);
  s->set_wpc(s, 1);
  s->set_raw_gma(s, 1);
  s->set_lenc(s, 1);

  s->set_hmirror(s, 1);
  s->set_vflip(s, 0);

  // Downsize (dcw)
  if (s->set_dcw) s->set_dcw(s, 1);

  s->set_colorbar(s, 0);
}

// ---------------- Camera init ----------------
void initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0; // use LEDC enums to be safe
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
  config.xclk_freq_hz = 20000000; // 20 MHz
  config.pixel_format = PIXFORMAT_JPEG;

  config.frame_size = FRAMESIZE_XGA;
  config.jpeg_quality = 4;
  config.fb_count = 2;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x\n", err);
    return;
  }

  applyCameraSettings();
}

// ---------------- WiFi reconnect helper ----------------
unsigned long lastWifiAttempt = 0;
void ensureWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  unsigned long now = millis();
  if (now - lastWifiAttempt < 2000) return; // try every 2s
  lastWifiAttempt = now;

  Serial.print("Connecting to WiFi ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 8000) {
    delay(200);
    Serial.print(".");
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.print("WiFi connected. IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println();
    Serial.println("WiFi connect timeout; will retry.");
  }
}

// ---------------- Streaming task ----------------
// Runs on core 0; takes frames and writes to streamClient
void streamTask(void* pvParameters) {
  while (true) {
    if (streaming && streamClient && streamClient.connected()) {
      camera_fb_t* fb = esp_camera_fb_get();
      if (!fb) {
        // camera buffer not ready
        vTaskDelay(pdMS_TO_TICKS(10));
        continue;
      }

      // Write frame boundary + headers
      // Use printf and write to avoid String allocations
      streamClient.printf("--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n", (unsigned)fb->len);

      // Write the JPEG buffer
      size_t written = streamClient.write(fb->buf, fb->len);

      // trailing CRLF
      streamClient.print("\r\n");

      esp_camera_fb_return(fb);

      // If write failed (client disconnected) stop
      if (!streamClient || !streamClient.connected() || written == 0) {
        streaming = false;
        if (streamClient) streamClient.stop();
        Serial.println("Stream client disconnected or write failed");
        // small delay before next loop to avoid spin
        vTaskDelay(pdMS_TO_TICKS(200));
        continue;
      }

      // Frame pacing: adjust for fps/quality tradeoff
      vTaskDelay(pdMS_TO_TICKS(30)); // ~30 ms between frames -> ~33 FPS theoretical (actual lower)
    } else {
      // No active client; yield
      vTaskDelay(pdMS_TO_TICKS(100));
    }
  }
}

// ---------------- Software PWM for LED ----------------
void pwmTask(void* pvParameters) {
  const int period = PWM_PERIOD_MS; // ms
  while (true) {
    uint8_t duty = ledDuty; // 0..255
    if (duty == 0) {
      digitalWrite(LED_GPIO, LOW);
      vTaskDelay(pdMS_TO_TICKS(period));
      continue;
    } else if (duty >= 255) {
      digitalWrite(LED_GPIO, HIGH);
      vTaskDelay(pdMS_TO_TICKS(period));
      continue;
    }

    // on-time in ms (float -> integer ms)
    float onTime = (duty / 255.0f) * period;
    int onMs = max(1, (int)round(onTime));          // at least 1 ms when duty>0
    int offMs = max(1, period - onMs);

    digitalWrite(LED_GPIO, HIGH);
    vTaskDelay(pdMS_TO_TICKS(onMs));
    digitalWrite(LED_GPIO, LOW);
    vTaskDelay(pdMS_TO_TICKS(offMs));
  }
}

// ---------------- Setup ----------------
void setup() {
  Serial.begin(115200);
  delay(1000);

  // Setup LED pin
  pinMode(LED_GPIO, OUTPUT);
  digitalWrite(LED_GPIO, LOW);
  ledDuty = 0;

  // Camera init
  initCamera();

  // WiFi
  ensureWiFi();

  // Server endpoints
  server.on("/stream", HTTP_GET, handleStream);
  server.on("/stop_stream", HTTP_GET, handleStopStream);
  server.on("/led", HTTP_GET, handleLED);
  server.on("/status", HTTP_GET, handleStatus);
  
  // CORS preflight handlers
  server.on("/stream", HTTP_OPTIONS, handleOptions);
  server.on("/stop_stream", HTTP_OPTIONS, handleOptions);
  server.on("/led", HTTP_OPTIONS, handleOptions);
  server.on("/status", HTTP_OPTIONS, handleOptions);

  server.begin();
  Serial.println("HTTP server started");
  Serial.print("Stream URL: http://");
  Serial.print(WiFi.localIP());
  Serial.println("/stream");

  // Create streaming task pinned to CORE 0 (camera heavy)
  // NOTE: stack size tuned for camera MJPEG operations; increase if you see crashes
  xTaskCreatePinnedToCore(
    streamTask,
    "streamTask",
    STREAM_TASK_STACK,
    NULL,
    1,        // priority
    NULL,
    0         // core 0
  );

  // Create PWM task (can run on either core)
  xTaskCreatePinnedToCore(
    pwmTask,
    "pwmTask",
    PWM_TASK_STACK,
    NULL,
    1,
    NULL,
    1         // core 1 (keep separate from camera task)
  );
}

// ---------------- Loop ----------------
void loop() {
  // Keep webserver responsive and handle non-stream requests
  server.handleClient();

  // Keep WiFi alive
  ensureWiFi();

  // small yield
  delay(2);
}
