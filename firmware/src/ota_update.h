#pragma once

// Actualizacion por WiFi (OTA): la placa va soldada y cerrada en la carcasa, asi que el firmware
// nuevo se sube por la red con `pio run -e ota -t upload` (ver platformio.ini).
//
// - otaSafeModeCheck(): llamar PRIMERO en setup(). Si la placa se reinicio por un fallo 3 veces
//   seguidas, entra en "modo seguro": solo WiFi + OTA, sin camara ni audio, y no sale de ahi hasta
//   recibir un firmware nuevo (o hasta apagarla y prenderla). Asi un firmware roto no obliga a
//   abrir la carcasa.
// - otaStart(): arranca una tarea que activa el OTA en cuanto hay WiFi y lo atiende siempre,
//   aunque el loop principal este ocupado o setup() se haya quedado esperando.
// - otaMarkStable(): llamar cuando el equipo lleva un rato funcionando bien (borra el contador).
// - otaInProgress(): true mientras se recibe un firmware; el loop debe dejar de trabajar.

void otaSafeModeCheck();
void otaStart();
void otaMarkStable();
bool otaInProgress();
