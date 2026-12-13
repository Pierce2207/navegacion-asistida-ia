# Plan MURDOCK 2.0 – Huawei ICT Competition 2026-2027 (categoría Innovation)

Escrito el 11 dic 2026. Meta: **primer puesto en la final regional y llegar a la global (Shenzhen, mayo 2027)**.
No hay garantías, pero este plan apunta a lo que más pesa en Innovation: tecnología difícil y bien hecha,
uso real de IA de Huawei, impacto medido con usuarios reales y una demo que no falle.

---

## 0. Esta semana (antes del 31 dic: cierra la inscripción)

| # | Tarea | Quién |
|---|---|---|
| 1 | Inscribirse en la competencia (la inscripción es individual; cierra el **31 dic 2026**) | los 3 |
| 2 | Preguntar a la **Huawei ICT Academy de la universidad** o a Huawei Perú: ¿la categoría **Innovation** está abierta en Perú este año? ¿Cuáles son las fechas de entrega del preliminar? ¿Hay créditos o cupones de Huawei Cloud para equipos? | líder |
| 3 | Conseguir el **profesor asesor**. El equipo es de 1 profesor y hasta 3 estudiantes a tiempo completo | líder |
| 4 | Crear la cuenta de **Huawei Cloud (sitio internacional)** y revisar qué región tiene ModelArts y MaaS más cerca (Santiago, México o Lima, si existe). Probar una inferencia de ejemplo | Claude Code + 1 |
| 5 | Comprar las placas ESP32-S3 CAM y los sensores (sección 5) y diseñar la **PCB v2** (S3 + 2 ToF + IMU, sin GPS) con las medidas oficiales. Se pide a JLCPCB apenas se mida una S3 real | 1 + Claude Code |

Si Innovation **no** está abierta en Perú, el plan igual sirve para otros concursos (ver la sección 9).

---

## 1. Reglas que condicionan todo (manual oficial 2025-2026)

- Hay que **usar la IA de Huawei**, sola o junto con nube, IoT, big data o móvil. Un equipo que no usa las
  tecnologías de Huawei que pide el problema **no puede participar**.
- La solución debe resolver un **escenario real**, tener **potencial comercial** y una **arquitectura técnica completa**.
- Se entregan **documentos técnicos, código y un video de demostración**. En la final regional y en la
  global hay **presentación en vivo**. El código de los finalistas se publica como código abierto (GitHub o Gitee).
- **No se puede reciclar un proyecto de otro concurso sin mejoras.** MURDOCK parte de Halo (IEEE SSCS
  Arduino Contest 2025): en el documento se dice claramente qué viene de Halo y qué es nuestro.
- Los derechos son nuestros. Huawei puede difundir el proyecto.

---

## 2. La historia que vamos a contar

> **MURDOCK: un compañero de movilidad que ve, entiende y aprende de toda la comunidad.**
> El dispositivo detecta peligros en el momento, sin internet, con un modelo entrenado en Huawei ModelArts
> con fotos de **veredas reales de Lima**. Avisa con vibración direccional y voz. Cada peligro que detecta
> alimenta un **mapa colectivo** en Huawei Cloud, que calcula **rutas seguras** para todos los usuarios y le
> da a las municipalidades datos para reparar la ciudad.

Tres ideas para el jurado:
1. **Colaboración dispositivo, borde y nube** (encaja con lo que Huawei promueve): reflejos en el
   dispositivo, visión en el celular y razonamiento y aprendizaje en la nube.
2. **Seguridad en capas:** si falla la IA o se cae la señal, igual avisa.
3. **Datos propios de Lima:** un dataset que no existe en ningún otro lado, publicado como código abierto.

---

## 3. Arquitectura 2.0

```
 CAPA 1 – Dispositivo (ESP32-S3)             CAPA 2 – Celular (borde)                 CAPA 3 – Huawei Cloud
 ─────────────────────────────────           ─────────────────────────────            ─────────────────────────────
 Sensor ToF/ultrasonido  -> reflejo <50 ms   Recibe video del ESP32 (WiFi)             ModelArts: entrena y reentrena
 IMU: caídas y desniveles -> SOS             MindSpore Lite: detector YOLO             el detector (dataset de Lima)
 Cámara -> stream al celular                 + profundidad -> qué, dónde y a           MaaS (LLM con herramientas):
 3 motores + voz                             cuántos metros                            agente que describe, conversa y
 Botón, GPS                                  Funciona SIN internet                     planifica
                                             Sube reportes anónimos (caras             IoTDA: dispositivos y telemetría
                                             difuminadas)                              FunctionGraph + GaussDB/RDS
                                                                                       (PostGIS): mapa de peligros,
                                                                                       agrupación, rutas seguras
                                                                                       OBS: fotos de peligros, dataset
                                                                                       Panel para municipalidades
```

### Qué se cambia a Huawei y qué se queda

| Hoy | MURDOCK 2.0 | Motivo |
|---|---|---|
| Gemini Live describe la escena | **Detector propio** (ModelArts → MindSpore Lite) + **LLM en Huawei Cloud MaaS** para conversar | Es lo obligatorio y el corazón técnico |
| Vercel (`api/`) | **FunctionGraph** (o un contenedor en CCE/ECS) | Todo el backend en Huawei Cloud |
| Supabase (Postgres + PostGIS) | **GaussDB o RDS for PostgreSQL** con PostGIS | Se migra `sql/hazards_schema.sql` casi igual |
| Firebase push | Se queda en Android. **Push Kit** solo si se hace la app en HarmonyOS | No sumar riesgo innecesario |
| Deepgram (voz) | Se queda por ahora | Huawei Cloud SIS no parece tener español: **verificarlo**. Si no tiene, explicarlo en el documento |
| OSM + OSRM (rutas) | Se queda, pero con **costos por peligro** (ruta segura) | La innovación está en los pesos, no en el mapa |

---

## 4. Las innovaciones (de más a menos importante)

Cada una tiene una métrica para mostrar en la presentación.

### A. Detector de peligros de Lima (lo central) ★★★
- **Dataset "Veredas de Lima":** 3 000 a 5 000 fotos tomadas con la propia cámara de MURDOCK a la altura
  del pecho, en varios distritos, de día, de noche y con neblina. Clases: hueco, buzón abierto, poste,
  moto o auto en la vereda, escalón de bajada, escalón de subida, sardinel, cable colgante, ambulante u
  obstáculo móvil, persona, bicicleta, vereda libre.
- Etiquetado en **ModelArts Data Labeling** (con autoetiquetado para ir más rápido), entrenamiento de un YOLO
  pequeño en ModelArts y exportación a **MindSpore Lite** para el celular.
- **Meta:** mAP@50 ≥ 0.6 en las clases críticas y ≥ 10 cuadros por segundo en un celular de gama media.
- Publicar el dataset como código abierto (mucho valor para el jurado).

### B. Distancia y dirección de cada peligro ★★★
- Profundidad monocular (un modelo chico tipo Depth-Anything, convertido a MindSpore Lite) combinada
  con la caja del detector: "poste a 2 m a la izquierda".
- **Tiempo para el choque:** con la velocidad de marcha (GPS + IMU), avisar antes cuanto más rápido se camina.
- La intensidad de los 3 motores crece cuanto más cerca está el peligro.

### C. Seguridad en capas ★★★
- **Reflejo sin IA:** un sensor ToF (VL53L1X, hasta unos 4 m) o un ultrasonido al frente → vibración en
  menos de 50 ms aunque se caiga el WiFi o el celular.
- **Desniveles:** un segundo ToF apuntando al piso detecta escalones de bajada y sardineles, la causa más
  peligrosa de caídas.
- **Caída del usuario:** la IMU detecta la caída → cuenta regresiva hablada de 15 s → SOS automático con GPS.

### D. Mapa colectivo y rutas seguras ★★
- Cada peligro con alta confianza y GPS se reporta solo y de forma anónima (caras y placas difuminadas en el
  celular antes de subir la foto).
- En la nube: agrupación de reportes (DBSCAN), confirmación por varios usuarios, y un **decaimiento** que
  borra el peligro si nadie lo vuelve a ver.
- **Ruta segura:** OSRM con penalización por tramo según los peligros activos. El usuario elige entre la
  ruta "más segura" y la "más corta".
- **Panel para municipalidades:** mapa de calor de peligros por distrito. Es el modelo de negocio B2G.

### E. Agente conversacional con herramientas ★★
- LLM de Huawei Cloud MaaS con herramientas: `describir_escena`, `buscar_lugar`, `iniciar_ruta`,
  `peligros_cerca`, `llamar_contacto`, `leer_texto`.
- Recibe lo que ve el detector, no la imagen cruda, así que responde rápido y gasta poco.
- Memoria de lugares frecuentes ("llévame a la casa de mi mamá").

### F. Lectura de buses y paraderos ★ (difícil y muy de Lima)
- Detectar un bus que llega y leer su ruta o número con OCR: "viene el 201, Javier Prado".
- Es una función que ningún competidor tiene en Lima. Se intenta solo si A, B y C ya están estables.

### G. Opcionales si sobra tiempo
- App del acompañante en **HarmonyOS** (ArkTS). Da puntos con Huawei, pero cuesta mucho.
- Palabra de activación local (ya estaba pendiente con Edge Impulse).

---

## 5. Hardware 2.0

| Cambio | Por qué |
|---|---|
| **ESP32-S3** con cámara (por ejemplo Freenove ESP32-S3-WROOM CAM o XIAO ESP32S3 Sense) en vez de la AI-Thinker | 8 MB de PSRAM, USB nativo (adiós al GPIO3 compartido y al grabador MB), más pines y más velocidad para transmitir video |
| Sensor **ToF VL53L1X** al frente y otro abajo, por I2C | Capas de seguridad C |
| **IMU** (MPU-6050 o BMI160), por I2C | Caídas, pasos y velocidad |
| Mismo audio (MAX98357A + INMP441), 3 motores y PCF8574 | Ya están probados |
| **PCB nueva de 2 capas pedida a JLCPCB** (se adapta el diseño actual con los scripts) | Se evita lo que nos hizo perder: el cableado a mano |
| **3 equipos armados**: uno para la demo, uno de repuesto y uno para pruebas con usuarios | Nunca más llegar con uno solo |

Al cambiar a S3 se tocan los pines del firmware: se hace en una rama nueva y se actualiza `docs/esquema-conexiones.html`.

### Lista de compras (para 3 equipos + repuestos)

| Comprar | Cantidad | Reemplaza a / nota |
|---|---|---|
| **Freenove ESP32-S3-WROOM CAM (N16R8)** | 4 | Reemplaza a la AI-Thinker. Trae USB-C nativo, así que ya no hace falta el grabador MB. Alternativa más chica: XIAO ESP32S3 Sense |
| **Cámara OV2640 gran angular de 120°**, conector de 24 pines | 4 | Ve más vereda y más costados. Comprobar que sea compatible con la placa elegida. Con 160° el borde del hueco de la carcasa (Ø14 mm) aparecería en la imagen salvo que se agrande |
| **Sensor ToF VL53L1X** | 7 | 2 por equipo (al frente y al piso). Los dos tienen la misma dirección I2C: se usa el pin XSHUT de cada uno conectado a P4 y P5 del PCF8574 |
| **IMU MPU-6050 (GY-521)** | 4 | Caídas, pasos y velocidad. Va al mismo bus I2C |
| **Buck de 5 V fijo, tipo Mini560 (3 A)** | 4 | Reemplaza al LM2596. Al ser fijo no se puede desajustar, y se evita lo que quemó la placa |
| **Cargador 2S USB-C (8.4 V)** | 4 | Reemplaza al cargador 3S equivocado. Se carga con un cargador de celular |
| BMS 2S + 2 celdas 18650 + portapilas | 3 juegos más | Ya hay uno: faltan los de los otros equipos |
| Micromotores de vibración | 6 a 9 | 3 por equipo; ya hay algunos |
| MAX98357A, INMP441, parlante, PCF8574 | 2 de cada uno | Para completar 3 equipos; ya funcionan |
| Interruptor, PTC 1.1 A, 1N5819, condensador 1000 µF y 100 µF, AMS1117 | 4 juegos | Los de la PCB |
| **Arnés de pecho tipo GoPro** | 2 o 3 | Sostiene MURDOCK firme y a la altura correcta. Sirve desde ya para sostener un celular y **empezar el dataset** |
| PCB v2 a JLCPCB | 5 placas | S3 + 2 ToF + IMU, sin GPS. La v1 actual (`hardware/pcb_murdock/`) **no se pide**: es para la AI-Thinker y el GPS, que ya no van |

**La carcasa impresa (`frente.stl` + tapa) se sigue usando.** La PCB v2 se diseña con los mismos 4 postes y
con el lente de la S3 alineado al hueco actual de la cámara. Cambios a mano con minitaladro:
una ventana de ~8 × 5 mm junto a la cámara para el ToF de adelante, otra en la pared de abajo, inclinada hacia
el piso, para el segundo ToF (los ToF no ven a través del plástico), y el cargador USB-C en la abertura USB que ya
existe. Para el arnés, pegar una base GoPro adhesiva en la tapa.

**El GPS pasa a ser opcional:** con el celular como parte del sistema, se usa el GPS del teléfono, que
es mejor y ya viene con A-GPS. El NEO-6M actual queda solo como respaldo.

**El celular de procesamiento:** cualquier Android de gama media de 2021 en adelante del equipo sirve
para empezar. Medir los cuadros por segundo del detector en ese celular.

---

## 6. Validación con usuarios (lo que más distingue a un primer puesto)

- Contactar a la **Unión Nacional de Ciegos del Perú**, CONADIS o un CEBE o CERCIL. Con 8 a 12 voluntarios, con consentimiento informado y acompañados.
- Recorrido fijo con obstáculos, hecho de tres formas: **solo bastón**, **bastón + MURDOCK sin red** y **bastón + MURDOCK completo**.
- Medir: choques o casi choques, tiempo del recorrido, falsas alarmas por minuto, puntaje **SUS** de usabilidad y comentarios grabados (con permiso).
- Medidas técnicas: latencia de punta a punta (de la cámara a la vibración), mAP en el set de Lima, horas de batería y consumo de datos por hora.
- Todo va en el documento técnico y unos 20 segundos van en el video.

---

## 7. Negocio (el jurado lo pide)

- **Costo de materiales** objetivo: menos de S/ 300 por equipo, calculado con la lista real de componentes. Comparación con bastones o lentes inteligentes comerciales, que cuestan cientos de dólares.
- **B2C subsidiado:** a través de ONG, programas del Estado o la seguridad social.
- **B2G:** el panel de peligros por distrito con suscripción para municipalidades. Los datos que reportan los usuarios se convierten en mantenimiento de veredas.
- **B2B:** licencia del dataset y del modelo de detección de veredas.
- Impacto: cifras de personas con discapacidad visual en Perú (sacarlas del INEI o del CONADIS con la fuente citada).

---

## 8. Cronograma

Supuesto: el preliminar se entrega a fines de febrero de 2027 y la final regional es en marzo. **Ajustarlo apenas se sepan las fechas reales de Innovation.**

| Fechas | Fase | Entregable verificable |
|---|---|---|
| 11–31 dic | **Arranque** | Inscripción hecha, profesor confirmado, cuenta de Huawei Cloud con inferencia de prueba, PCB pedida, 3 juegos de componentes comprados (S3, ToF, IMU) |
| 1–15 ene | **Base estable** | Backend migrado a Huawei Cloud (mapa de peligros + SOS funcionando), firmware en S3 con video al celular, 1 500 fotos tomadas |
| 16–31 ene | **IA v1** | Detector v1 entrenado en ModelArts y corriendo en el celular con MindSpore Lite; capa ToF + IMU funcionando. **Grabar un video de respaldo ya** |
| 1–20 feb | **Integración** | Distancia + motores proporcionales, agente LLM con herramientas, rutas seguras, 3 equipos armados en la PCB. **Congelar funciones el 20 feb** |
| 21–28 feb | **Entrega preliminar** | Documento técnico, código abierto en GitHub y video de 3 a 5 minutos |
| marzo | **Final regional** | Pruebas con usuarios hechas, presentación ensayada 10 veces, demo con equipo de repuesto |
| abr–may | **Final global** | Detector v2 con más datos, lectura de buses, mapa con datos reales de varios distritos |

Reglas para no repetir lo de diciembre:
- **Congelar funciones dos semanas antes de cada entrega.** Después de eso solo se arreglan errores.
- **Un video de demostración vigente siempre**, regrabado en cada fase.
- **El equipo de demo no se toca** la semana de la presentación. Se prueba en el de repuesto.
- **Modo demo sin internet:** detector y ToF funcionan aunque falle el WiFi del lugar.
- Alimentación siempre con batería y BMS, nunca por el USB de la laptop.

---

## 9. Reparto de trabajo

| Persona | Se encarga de |
|---|---|
| Estudiante 1 (hardware) | ESP32-S3, ToF, IMU, PCB y armado de los 3 equipos, batería |
| Estudiante 2 (IA) | Fotos, etiquetado, entrenamiento en ModelArts, MindSpore Lite, métricas |
| Estudiante 3 (app y nube) | App del celular (video, detector, reportes), Huawei Cloud (FunctionGraph, base de datos, IoTDA), panel municipal |
| Profesor | Contacto con la ONG, ética y consentimiento, revisión del documento |
| Claude Code | Firmware, backend, migración, scripts de entrenamiento y conversión, PCB, documento técnico y guion del video |

Si Innovation no está abierta en Perú, el mismo trabajo sirve para otros concursos de innovación o de tecnología
para la discapacidad (por ejemplo los de IEEE, ferias universitarias o fondos de innovación como los de
ProInnóvate o CONCYTEC). Hay que revisar cada convocatoria.

---

## 10. Pendiente de verificar (no lo pude confirmar)

- Si **Innovation** está abierta en Perú en 2026-2027, y sus fechas.
- Qué región de Huawei Cloud tiene **ModelArts** y **MaaS** disponibles para cuentas de Perú, y con qué modelos.
- Si **Huawei Cloud SIS** reconoce y sintetiza voz en español. Lo que encontré dice que solo chino o inglés.
- Si hay **créditos gratis** de Huawei Cloud para los equipos del concurso.
- Los criterios de evaluación de Innovation y su peso. El manual 2025-2026 no los detalla.

Fuentes: [manual oficial 2025-2026](https://e-file.huawei.com/marketingcloud/pep/asset/20000001/Material/31c5d10974c24bfeb4156279db03dabc/M3T1A669N1207735409169788983/Huawei%20ICT%20Competition%202025_2026%20Manual-20251216.pdf),
[inscripciones 2026-2027 (Zoom Tecnológico)](https://www.zoomtecnologico.com/2026/11/03/ict-competition-2026-2027/),
[TrendTIC](https://www.trendtic.cl/2026/10/se-abrio-las-inscripciones-para-ict-competition-2026-2027-certamen-internacional-dirigido-a-estudiantes-de-educacion-superior-en-areas-tic/),
[documentación de Huawei Cloud SIS](https://support.huaweicloud.com/intl/en-us/productdesc-sis/productdesc-sis.pdf),
[Huawei Cloud en Latinoamérica (COMPASS)](https://www.huaweicloud.com/intl/en-us/news/20250520195845059.html).
