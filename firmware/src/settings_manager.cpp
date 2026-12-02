#include "settings_manager.h"
#include <WiFi.h>

SettingsManager::SettingsManager(const String& apiUrl) 
    : notificationsApiUrl(apiUrl), lastFetchTime(0) {
}

bool SettingsManager::fetchSettings() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("❌ WiFi not connected - cannot fetch settings");
        return false;
    }
    
    HTTPClient http;
    String settingsUrl = notificationsApiUrl + "/settings?device_id=companion_app";
    
    Serial.printf("📡 Fetching settings from: %s\n", settingsUrl.c_str());
    
    if (http.begin(settingsUrl)) {
        http.addHeader("Content-Type", "application/json");
        http.setTimeout(10000); // 10 second timeout
        
        int httpCode = http.GET();
        Serial.printf("Settings API HTTP Response Code: %d\n", httpCode);
        
        if (httpCode == HTTP_CODE_OK) {
            String response = http.getString();
            
            // Parse JSON response
            JsonDocument doc;
            DeserializationError error = deserializeJson(doc, response);
            
            if (error) {
                Serial.printf("❌ Failed to parse settings JSON: %s\n", error.c_str());
                http.end();
                return false;
            }
            
            // Extract language setting
            if (doc.containsKey("language")) {
                currentSettings.language = doc["language"].as<String>();
                currentSettings.volume = doc["volume"] | 50;
                currentSettings.hasDemoMode = doc["demo_mode"].is<bool>();
                currentSettings.demoMode = doc["demo_mode"] | false;
                currentSettings.isValid = true;
                lastFetchTime = millis();
                
                Serial.printf("✅ Settings fetched successfully. Language: %s\n", currentSettings.language.c_str());
                http.end();
                return true;
            } else {
                Serial.println("❌ Language setting not found in response");
                
                // Print available keys for debugging
                Serial.println("Available keys in response:");
                JsonObject obj = doc.as<JsonObject>();
                for (JsonPair kv : obj) {
                    Serial.printf("  - %s\n", kv.key().c_str());
                }
            }
        } else {
            String error_response = http.getString();
            Serial.printf("❌ HTTP Error Code: %d\n", httpCode);
            Serial.println("Error Response: " + error_response);
        }
        
        http.end();
    } else {
        Serial.println("❌ Failed to begin HTTP connection to settings API");
    }
    
    return false;
}

UserSettings SettingsManager::getSettings() {
    // Check if cache is expired or invalid
    if (!currentSettings.isValid || (millis() - lastFetchTime > CACHE_DURATION)) {
        Serial.println("Settings cache expired or invalid, fetching new settings...");
        // A couple of retries: the WiFi sometimes drops right after connecting, and a failed
        // fetch at boot left the whole session in the fallback language
        bool fetched = false;
        for (int attempt = 0; attempt < 3 && !fetched; attempt++) {
            if (attempt > 0) {
                delay(2000);
            }
            fetched = fetchSettings();
        }
        if (!fetched) {
            Serial.println("Failed to fetch settings, using defaults");
            // Return default settings if fetch fails. Spanish: it's the language of this
            // project's users, and the app's own default.
            UserSettings defaultSettings;
            defaultSettings.language = "es";
            defaultSettings.isValid = true;
            return defaultSettings;
        }
    }
    
    return currentSettings;
}

String SettingsManager::getLanguage() {
    UserSettings settings = getSettings();
    return settings.language;
}

bool SettingsManager::refreshSettings() {
    return fetchSettings();
}

bool SettingsManager::pushDemoMode(bool on) {
    if (WiFi.status() != WL_CONNECTED) {
        return false;
    }
    HTTPClient http;
    if (!http.begin(notificationsApiUrl + "/settings")) {
        return false;
    }
    http.addHeader("Content-Type", "application/json");
    http.setTimeout(10000);
    int code = http.POST(String("{\"device_id\":\"companion_app\",\"demo_mode\":") + (on ? "true" : "false") + "}");
    http.end();
    Serial.printf("📡 Demo mode saved to the app settings: HTTP %d\n", code);
    if (code == HTTP_CODE_OK) {
        currentSettings.demoMode = on;
        return true;
    }
    return false;
}
