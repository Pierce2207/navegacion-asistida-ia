#ifndef SETTINGS_MANAGER_H
#define SETTINGS_MANAGER_H

#include <Arduino.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

struct UserSettings {
    String language;
    int volume;  // 0-100, from the app's volume slider
    bool demoMode;     // interruptor "Modo demo" de la app
    bool hasDemoMode;  // false si la base de datos aun no tiene la columna demo_mode
    bool isValid;

    UserSettings() : language("es"), volume(50), demoMode(false), hasDemoMode(false), isValid(false) {}
};

class SettingsManager {
private:
    String notificationsApiUrl;
    UserSettings currentSettings;
    unsigned long lastFetchTime;
    static const unsigned long CACHE_DURATION = 300000; // 5 minutes cache

public:
    SettingsManager(const String& apiUrl);

    // Fetch settings from the API
    bool fetchSettings();

    // Get current settings (fetches if cache expired)
    UserSettings getSettings();

    // Get language setting specifically
    String getLanguage();

    // Force refresh settings
    bool refreshSettings();

    // Last settings fetched (no network access)
    const UserSettings& cached() const { return currentSettings; }

    // Saves the demo switch in the app's settings (after a voice change)
    bool pushDemoMode(bool on);
};

#endif
