#include "ota_update.h"

#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoOTA.h>
#include <esp_system.h>
#include "secrets.h"

// Definido en secrets.cpp (no se sube a git). "weak": si una copia vieja de secrets.cpp no lo
// tiene, el firmware igual compila y el OTA queda desactivado en vez de quedar abierto sin clave.
extern const char* OTA_PASSWORD __attribute__((weak));

static const char* OTA_HOSTNAME = "murdock";        // se sube a murdock.local
static const int CRASHES_FOR_SAFE_MODE = 3;

// Sobrevive a los reinicios por software/fallo (no al apagado). El "magic" distingue un valor
// guardado de la basura que trae la RAM al prender.
static RTC_NOINIT_ATTR uint32_t crashMagic;
static RTC_NOINIT_ATTR uint32_t crashCount;
static const uint32_t CRASH_MAGIC = 0x4D555244;      // "MURD"

static volatile bool otaBusy = false;
static bool otaReady = false;

bool otaInProgress() { return otaBusy; }

void otaMarkStable() {
    crashMagic = CRASH_MAGIC;
    crashCount = 0;
}

static bool otaPasswordSet() {
    return &OTA_PASSWORD != nullptr && OTA_PASSWORD && OTA_PASSWORD[0];
}

// Activa el OTA. Solo con WiFi conectado (ArduinoOTA y mDNS necesitan la red).
static void otaBeginIfReady() {
    if (otaReady || WiFi.status() != WL_CONNECTED) return;
    ArduinoOTA.setHostname(OTA_HOSTNAME);
    ArduinoOTA.setPassword(OTA_PASSWORD);
    ArduinoOTA.onStart([]() {
        otaBusy = true;
        Serial.println("\n[OTA] Recibiendo firmware nuevo...");
    });
    ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
        static int lastPct = -1;
        int pct = total ? done * 100 / total : 0;
        if (pct / 10 != lastPct / 10) Serial.printf("[OTA] %d%%\n", pct);
        lastPct = pct;
    });
    ArduinoOTA.onEnd([]() {
        Serial.println("[OTA] Listo, reiniciando.");
        otaMarkStable();
    });
    ArduinoOTA.onError([](ota_error_t error) {
        Serial.printf("[OTA] Error %u (1=clave, 2=inicio, 3=conexion, 4=recepcion, 5=final)\n", error);
        otaBusy = false;
    });
    ArduinoOTA.begin();
    otaReady = true;
    Serial.printf("[OTA] Activo: %s.local (%s)\n", OTA_HOSTNAME, WiFi.localIP().toString().c_str());
}

static void otaTask(void*) {
    for (;;) {
        otaBeginIfReady();
        if (otaReady) ArduinoOTA.handle();  // durante una subida se queda aqui hasta terminar
        vTaskDelay(pdMS_TO_TICKS(otaBusy ? 1 : 50));
    }
}

void otaStart() {
    if (!otaPasswordSet()) {
        Serial.println("[OTA] Desactivado: falta OTA_PASSWORD en secrets.cpp");
        return;
    }
    // Nucleo 0, prioridad baja: no le quita tiempo al audio; 4 KB de pila alcanzan
    xTaskCreatePinnedToCore(otaTask, "OTA", 4096, NULL, 1, NULL, 0);
}

// Conecta solo el WiFi (red de casa y luego el hotspot), sin nada del resto del firmware
static void safeModeConnectWiFi() {
    WiFi.mode(WIFI_STA);
    const char* ssids[] = {WIFI_SSID, WIFI_SSID_2, WIFI_SSID_3};
    const char* passes[] = {WIFI_PASSWORD, WIFI_PASSWORD_2, WIFI_PASSWORD_3};
    for (int n = 0; n < 3; n++) {
        if (!ssids[n] || !ssids[n][0]) continue;
        WiFi.disconnect();
        WiFi.begin(ssids[n], passes[n]);
        for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(500);
        if (WiFi.status() == WL_CONNECTED) return;
    }
}

void otaSafeModeCheck() {
    esp_reset_reason_t reason = esp_reset_reason();
    bool crashed = reason == ESP_RST_PANIC || reason == ESP_RST_INT_WDT ||
                   reason == ESP_RST_TASK_WDT || reason == ESP_RST_WDT;
    if (crashMagic != CRASH_MAGIC || !crashed) {
        otaMarkStable();
        return;
    }
    crashCount++;
    Serial.printf("[OTA] Reinicio por fallo #%u (motivo %d)\n", crashCount, reason);
    if (crashCount < CRASHES_FOR_SAFE_MODE || !otaPasswordSet()) return;

    Serial.println("[OTA] MODO SEGURO: solo WiFi + OTA. Subir un firmware corregido con -e ota.");
    for (;;) {
        if (WiFi.status() != WL_CONNECTED) safeModeConnectWiFi();
        otaBeginIfReady();
        if (otaReady) ArduinoOTA.handle();
        delay(20);
    }
}
