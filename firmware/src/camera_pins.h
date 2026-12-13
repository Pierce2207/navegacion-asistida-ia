#ifndef CAMERA_PINS_H
#define CAMERA_PINS_H

#ifdef BOARD_FREENOVE_WROVER
// Camera Configuration - Freenove ESP32-WROVER CAM (env:freenove)
#define PWDN_GPIO_NUM     -1
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM     21
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       19
#define Y4_GPIO_NUM       18
#define Y3_GPIO_NUM        5
#define Y2_GPIO_NUM        4
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22
#else
// Camera Configuration - AI-Thinker ESP32-CAM (OV3660)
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
#endif

// Pines de los modulos que cambian entre placas. En la Freenove el GPIO4 es de la camara y el
// GPIO3 lo usa su propio USB, asi que el SCL del PCF8574 va al 33 y el TX del GPS al 32.
#ifdef BOARD_FREENOVE_WROVER
#define HAPTIC_SDA_PIN    15
#define HAPTIC_SCL_PIN    33
#define GPS_UART_RX_PIN   32
#else
#define HAPTIC_SDA_PIN    15
#define HAPTIC_SCL_PIN     4
#define GPS_UART_RX_PIN    3
#endif

#endif
