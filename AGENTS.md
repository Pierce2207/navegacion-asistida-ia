# Guía para agentes de código (OpenCode, Codex, Claude Code)

Asistente portátil de navegación para personas con baja visión (proyecto universitario, Lima, Perú).
Basado en Halo (IEEE SSCS Arduino Contest 2025). El equipo habla español: responder en español.

## Estado al 13 dic 2026
- **MURDOCK v1 no llegó a exponerse:** el 4 dic la AI-Thinker se quemó durante el armado final
  (3V3 en corto, LM2596 quemado). El firmware v1 compila para `esp32cam` y para el repuesto
  **Freenove ESP32-WROVER CAM** (`env:freenove` / `freenove_demo`: 2 motores, SCL en GPIO33, GPS en GPIO32).
- **Siguiente meta: Huawei ICT Competition 2026-2027, categoría Innovation.** Plan completo en
  `docs/plan_huawei_ict_2027.md`. Inscripción hasta el **31 dic 2026**. Falta confirmar con la Huawei ICT
  Academy que Innovation esté abierta en Perú. Regla clave: **hay que usar IA de Huawei** (ModelArts, MaaS,
  MindSpore Lite).
- **MURDOCK 2.0 (planificado, nada implementado aún):** ESP32-S3 CAM que manda video al celular; el celular
  corre un detector propio (entrenado en ModelArts con fotos de veredas de Lima, exportado a MindSpore Lite)
  sin internet; 2 sensores ToF VL53L1X (al frente y al piso, XSHUT en P4/P5 del PCF8574) + IMU MPU-6050
  como capa de seguridad sin IA; backend migrado a Huawei Cloud; GPS del celular (el NEO-6M sale).
  3 equipos armados para el concurso. La carcasa impresa actual se reutiliza.
- **Lección del concurso perdido:** avisar desde el inicio qué es lo más riesgoso (armado y alimentación),
  congelar funciones 2 semanas antes de cada entrega, tener siempre un video de demo y un equipo de repuesto.

## Reglas
- Secretos en `firmware/src/secrets.cpp` y `firmware/src/secrets.h` (ambos en .gitignore;
  plantilla `secrets.cpp.example`) y en `app/.env`. **Nunca** imprimir, copiar ni subir sus valores.
- Antes de cada commit, revisar el diff buscando claves (`AIza`, `sk-`, contraseñas).
- Commit y push solo cuando el usuario lo pida. Hacer push a `main` despliega el backend en Vercel.
- No cambiar pines del firmware: la placa soldada sigue `docs/esquema-conexiones.html`.

## Estructura
```
firmware/   ESP32-CAM (PlatformIO, Arduino). Entornos: esp32cam (real) y demo (GPS simulado)
  src/main.cpp            loop, botón/SOS, motores, alertas, glue de navegación, red de peligros
  src/vision_assistant.*  Gemini Live por WebSocket: frames cada 2 s, audio de la pregunta, WiFi
  src/gemini_config.h     prompt del sistema y herramientas (systemAction, getDirections, stopNavigation)
  src/navigation.*        guía giro a giro con la ruta de api/navigation.js
  src/ota_update.*        actualización por WiFi (ArduinoOTA) y modo seguro
  src/TTS.cpp             voz Deepgram aura-2-celeste-es (MP3 -> PCM 16 kHz -> MAX98357A)
  src/deepgram_client.cpp búsqueda de la palabra "vision" (8 kHz)
  src/settings_manager.*  lee /settings (idioma, volumen); por defecto español
  lib/haptic/             PCF8574: 3 motores (P0 izq, P1 centro, P2 der) y botón (P3)
api/        backend en Vercel: index.ts (/settings, /notifications, /alerts), hazards.js, navigation.js
sql/        esquemas de Supabase (app_schema.sql, hazards_schema.sql con PostGIS)
app/        app "Murdock" del acompañante (Expo / React Native, Firebase push, Supabase), en español
docs/       guía de construcción, hoja de conexiones pin por pin, guion del video,
            plan_huawei_ict_2027.md (plan de MURDOCK 2.0 para la Huawei ICT Competition)
hardware/pcb_murdock/  PCB v1 (AI-Thinker + GPS) en KiCad 10, generada por scripts (ver su README):
  murdock_base.kicad_pcb       2 capas, DRC limpio, Gerbers para JLCPCB en fabricacion/
  murdock_base_1cara.kicad_pcb una cara para planchar (25 puentes), PDFs en fabricacion/una_cara/
  scripts/  build_board.py y apply_routes.py (Python de KiCad), route.py (ruteador A* propio, numpy)
  La v1 ya NO se va a pedir: la v2 (S3 + ToF + IMU, sin GPS) se diseña al medir una S3 real
huawei/     pruebas de Huawei Cloud: prueba_maas.py (LLM por API compatible con OpenAI);
            la clave va en huawei/.env (gitignored)
```

## Cómo funciona
- El ESP32-CAM habla directo con **Gemini Live** (video + audio, modelo `gemini-3.1-flash-live-preview`)
  y **Deepgram** (palabra de activación y voz). Gemini no responde con audio: responde con llamadas
  a herramientas que el ESP ejecuta (hablar, vibrar, pedir ruta).
- Todo lo que necesita base de datos o claves de servidor pasa por la **API de Vercel**
  (`https://navegacion-asistida-ia.vercel.app`): Supabase guarda alertas, ajustes, tokens y peligros;
  Firebase manda la notificación push al celular.
- Rutas a pie: `api/navigation.js` usa OpenStreetMap (Nominatim para buscar/geocodificar, OSRM foot
  para la ruta), une giros a menos de 15 m y devuelve las indicaciones en español.
- Peligros compartidos: un `obstacle_alert` de un peligro fijo (hueco, escalón, poste, obra) con GPS
  real se reporta (POST /api/hazards); 3 reportes cercanos lo verifican; cada 15 s el ESP consulta los
  verificados a <15 m y avisa una vez por peligro.

## Compilar y subir el firmware
```
cd firmware
pio run -e esp32cam -t upload    # real
pio run -e demo -t upload        # GPS simulado en Plaza San Martín, camina a la siguiente esquina cada 20 s
pio device monitor               # 115200 baudios
```
- **Por WiFi (OTA), con la placa cerrada:** `pio run -e ota -t upload` (o `-e demo_ota`). PC y placa en la
  misma red; sube a `murdock.local` o a la IP con `--upload-port`. La clave es `OTA_PASSWORD` en
  `secrets.cpp` (la pasa `ota_auth.py`). Tabla de particiones `min_spiffs.csv` (2 × 1.9 MB). Tras 3
  reinicios por fallo seguidos entra en modo seguro (solo WiFi + OTA) hasta recibir firmware nuevo.
  `src/ota_update.*`.
- Si `pio` no está en el PATH: `%USERPROFILE%\.platformio\penv\Scripts\pio.exe`.
- **Antes de subir, desconectar el TX del GPS de GPIO3** (comparte pin con la programación). Si no:
  "Serial data stream stopped". Si falla por ruido, bajar la velocidad: `PLATFORMIO_UPLOAD_SPEED=115200`.
- "Could not open COM6, port is busy": cerrar el monitor serie.
- Flags de prueba (vía `PLATFORMIO_BUILD_FLAGS`): `TEST_FAKE_GPS_LAT/LON`, `TEST_FAKE_WALK`,
  `TEST_FAKE_WALK_MS`, `TEST_HAPTICS`, `TEST_COMMAND_AFTER_MS` + `TEST_COMMAND_TEXT`.

## Hardware (resumen; detalle en docs/esquema-conexiones.html)
AI-Thinker ESP32-CAM (4 MB PSRAM, cámara OV2640) · MAX98357A: BCLK 12, LRC 13, DIN 2 · INMP441:
SCK 14, WS 13, SD 2 (I2S STAND_MSB) · GPS NEO-6M: TX -> GPIO3 · PCF8574 0x20: SDA 15, SCL 4, a 3.3 V ·
motores con PNP 2N3906 (activo en LOW) · alimentación: 2×18650 + BMS HX-2S-JH20 + LM2596 a 5.0 V al pin 5V.

## Problemas conocidos y lecciones
- **Bajones de voltaje (brownout) y WiFi que se cae** con buena señal: casi siempre es la
  alimentación (cable o puerto USB débil). Con baterías + LM2596 + condensador de 1000 µF se evita.
  El motor se apaga antes de que suene el parlante por la misma razón.
- **Memoria TLS:** cada conexión HTTPS usa ~40 KB de RAM interna; no abrir dos a la vez
  (`priority_request`, `navNetwork()`, `deviceBusyForNetwork()` coordinan esto).
- Al editar C++ con scripts, `\n` dentro de strings se convierte en un salto de línea real y rompe la
  compilación: usar un editor o escapar bien.
- Gemini a veces narra un peligro sin usar `obstacle_alert`; `handleSystemAction` lo detecta por
  palabras ("muy cerca", "bloqueado", "cuidado") y lo convierte en alerta.
- Si el WiFi falla al arrancar, los ajustes se reintentan 3 veces y el idioma queda en español.
- Supabase (plan gratis) se pausa por inactividad: entrar al dashboard y darle "Resume project".

## Pendientes (al 13 dic 2026; detalle y cronograma en docs/plan_huawei_ict_2027.md)
- Antes del 31 dic: inscripción de los 3, profesor asesor, confirmar que Innovation esté abierta en Perú.
- Cuenta de Huawei Cloud (sitio internacional) + clave de MaaS en `huawei/.env` → correr
  `python huawei\prueba_maas.py` y comparar la latencia con Gemini (~1 s).
- Comprar (lista en el plan, sección 5): 4 Freenove ESP32-S3-WROOM CAM N16R8, cámaras OV2640 de 120°,
  7 VL53L1X, 4 MPU-6050, buck 5 V fijo tipo Mini560, cargador 2S USB-C, arnés de pecho tipo GoPro.
- Empezar ya el dataset "Veredas de Lima" con un celular en el arnés de pecho.
- Diseñar la PCB v2 (reusar los scripts de `hardware/pcb_murdock/`) con el lente alineado al hueco de la
  carcasa actual; pedirla a JLCPCB apenas se mida una S3 real.
- APK de la app: `eas build -p android --profile preview` (subir antes las variables `EXPO_PUBLIC_*`).
- Supabase (plan gratis) se pausa por inactividad; con la migración a Huawei Cloud deja de usarse.
