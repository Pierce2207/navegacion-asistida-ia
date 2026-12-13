# PCB base de MURDOCK (ESP32-CAM AI-Thinker)

Placa de 100 × 77 mm y 2 capas que reemplaza el cableado. La ESP32-CAM va **por debajo**, enchufada,
con la cámara mirando al hueco del piso de la carcasa (`frente.stl`). Los demás módulos van arriba.
La placa se atornilla a los 4 postes de la caja.

- `murdock_base.kicad_pcb`: el diseño. Se abre con KiCad 10.
- `fabricacion/murdock_base_gerbers_JLCPCB.zip`: el archivo que se sube a JLCPCB.
- `fabricacion/murdock_base_1a1_arriba.pdf` y `..._abajo.pdf`: para imprimir a escala real y verificar.
- `fabricacion/vista3d_*.png`: vistas 3D.
- `drc_final.txt`: DRC sin errores ni conexiones faltantes.
- `scripts/`: generan todo desde cero (ver abajo).

## Antes de pedirla: verificar con el PDF 1:1

Imprime `murdock_base_1a1_arriba.pdf` en A4 al **100 %**, sin "ajustar a la página", y comprueba que el
borde mida 100 mm. Luego pon cada pieza encima y revisa que sus pines caigan en los agujeros:

| Pieza | Qué revisar |
|---|---|
| ESP32-CAM | Que los pines salgan por el lado contrario a la cámara (como en el grabador MB) y que el lente caiga en el círculo "LENTE" del PDF de abajo |
| LM2596 | Pads en las esquinas separados **38 × 15 mm**, con IN+ y OUT+ del mismo lado largo. Es lo menos seguro: medir el módulo |
| MAX98357A | Orden LRC, BCLK, DIN, GAIN, SD, GND, VIN. El módulo queda acostado a la derecha del zócalo J4 (rectángulo de F.Fab) |
| Postes de la caja | Los 4 agujeros coinciden con los postes (84 × 65 mm). H4 es ovalado porque en el STL ese poste está ~1 mm corrido |

Si algo no coincide, se corrige en `scripts/build_board.py` y se regenera.

## Pedido en JLCPCB

Subir el zip. Valores: 2 capas, 1.6 mm, 100 × 77 mm (lo detecta solo), HASL, cualquier color.
No hace falta ensamblado: todo es de agujero pasante salvo U2 (SOT-223, fácil de soldar a mano).

## Lista de componentes

| Ref | Componente | Nota |
|---|---|---|
| J1, J2 | Tira hembra 1×8, 2.54 mm | Se sueldan **por debajo** (lado de la cámara) |
| J4 | Tira hembra 1×7, 2.54 mm | Para el MAX98357A |
| J5 | JST-XH 6 pines vertical (B6B-XH-A) | Micrófono: 3V3, GND, L/R, WS, SCK, SD |
| J3, J6, J8, J9, J10, J11 | JST-XH de entrada lateral (S2B/S3B-XH-A) | Batería, GPS, motor izq. (J8), motor der. (J9), botón (J10), motor centro (J11) |
| J7 | Tira macho 1×4 | Programación por USB-serie: GND, TX, RX, IO0 |
| JP1 | Tira macho 1×2 + jumper | Une el TX del GPS con U0R. **Quitarlo para grabar** |
| U1 | Módulo LM2596 | Ajustar a 5.0 V sin carga antes de soldarlo |
| U2 | AMS1117-3.3 (SOT-223) | 3.3 V propio para mic, PCF8574 y motores |
| U3 | PCF8574P (DIP-16) + zócalo | Dirección 0x20 (A0–A2 a GND) |
| F1 | Fusible PTC rearmable 1.1 A, radial | Protege si algo se pone en corto |
| D1 | 1N5819 | Protege contra la batería conectada al revés |
| D2, D3, D4 | 1N4148 | Diodos de los motores |
| Q1, Q2, Q3 | S8550 o 2N3906 (PNP), TO-92 | Orden de patas E B C, impreso en la placa |
| R1, R2, R5 | 10 kΩ | R1/R2: pull-up I2C. R5: GPIO12 en bajo al arrancar |
| R3, R4, R6 | 470 Ω | Base de los transistores |
| C1 | 1000 µF 10 V | Salida de 5 V |
| C4 | 10 µF | Entrada del AMS1117 |
| C5 | 100 µF 6.3 V | Salida de 3.3 V |
| C3 | 100 nF cerámico | Junto al PCF8574 |
| TP1–TP3 | Puntos de prueba | +5V, +3V3, GND |
| — | 4 separadores de nylon M2.5 de 5 mm + tornillos | Suben la placa para que la cámara no choque con el piso |

## Montaje

1. Soldar primero lo bajo (resistencias, diodos, U2), luego zócalos y conectores, y al final C1 y el LM2596.
2. **Antes de poner módulos:** medir en ohmios entre TP1 (+5V) y TP3 (GND), y entre TP2 (+3V3) y TP3.
   Los dos deben dar más de 100 Ω.
3. Conectar solo la batería y medir: TP1 = 5.0 V, TP2 = 3.3 V. Recién después enchufar ESP, MAX y PCF8574.
4. Atornillar la placa a los postes con los separadores de 5 mm. Si el lente queda lejos del hueco o
   choca, cambiar el largo del separador o agregar arandelas.

## Cuidados

- La ventana rectangular queda **encima de la antena** de la ESP32-CAM. No pegar metal ni cables sobre ella.
  Sirve también para pasar los cables del parlante hacia el piso.
- La tapa tiene dos barras de ~15 mm que bajan sobre los costados izquierdo y derecho de la placa. Por eso
  los conectores de esos bordes son de entrada lateral. Al cerrar, verificar que no aprieten nada.
- Firmware: compilar con `pio run -e esp32cam`, sin cambios. Los 3 motores siguen el mapa del firmware:
  P0 izquierdo (J8), P1 centro (J11), P2 derecho (J9). No usar `-DHAPTIC_TWO_MOTORS` con esta placa.

## Huecos en la carcasa para los cables de los motores

Medidas por fuera de `frente.stl`: la altura se mide desde la cara de la cámara (el piso) y el largo
desde la pared de abajo (la del parlante, sin aberturas). Suponen la placa sobre separadores de 5 mm.

| Motor | Conector | Salida del cable |
|---|---|---|
| Izquierdo | J8, borde izquierdo | Pared izquierda: el hueco redondo de Ø8 mm que ya existe (a 80 mm, altura 35 mm), si no se usa para otra cosa. Si no, un hueco nuevo de Ø5 mm a 48 mm y altura 29 mm (libre de la rejilla y del soporte exterior) |
| Derecho | J9, borde derecho | Pared derecha: la ranura que ya existe (52–56 mm, altura 32–42 mm). No hace falta perforar |
| Centro | J11, borde derecho | Queda **dentro de la caja**: pegarlo en el piso por dentro, lejos del lente y del parlante. Así vibra en el centro del pecho |

No perforar junto a los conectores, a la altura de la placa: por fuera de cada pared lateral hay un soporte
(izquierda: 55–74 mm, altura 16–34 mm; derecha: 62–80 mm, altura 18–36 mm). Pasar los cables con un
nudo o una gota de silicona por dentro para que un tirón no arranque el conector.

## Versión casera de una cara (planchado)

`murdock_base_1cara.kicad_pcb` es la misma placa (mismas piezas y posiciones) pero con todo el cobre
**abajo**, para hacerla en casa con transferencia de tóner. Lo que no cabe en una cara va con **25 puentes**
de alambre aislado por arriba (W1–W25), y las pistas van solo rectas o a 45°. DRC: 0 errores y 0 conexiones faltantes (`drc_1cara.txt`); solo
quedan avisos de serigrafía, que en casa no se imprime, y de agujeros de puente bajo piezas, que son normales.

Archivos en `fabricacion/una_cara/`:
- `murdock_1cara_PLANCHAR_cobre.pdf`: 3 copias del cobre en A4, listas para planchar. **No hay que espejarlas.**
  El texto MURDOCK sale al revés en el papel y queda al derecho en el cobre.
- `murdock_1cara_guia_montaje.pdf`: vista desde arriba con las piezas y los puentes; en la página 2 está
  la tabla de puentes con coordenadas y largo.

Pasos:
1. Imprimir en impresora **láser** al 100 % (sin "ajustar a la página") en papel couché o de revista.
   Comprobar con la regla de la hoja que mida 50 mm.
2. Lijar la placa virgen con lija fina y limpiarla con alcohol. Planchar la hoja boca abajo sobre el cobre,
   sin vapor y con la plancha al máximo, durante 3 a 5 minutos con presión. Remojar y sacar el papel.
   Retocar las pistas cortadas con plumón indeleble.
3. Atacar con cloruro férrico. Quitar el tóner con acetona o lija fina.
4. Perforar con minitaladro, usando los puntitos blancos como guía. Brocas: 0.8 mm (resistencias, diodos,
   tiras), 1.0 mm (puentes, conectores, transistores), 1.5 mm (LM2596) y 3 mm (los 4 de montaje; el ovalado H4
   se agranda un poco con lima).
5. Soldar **primero los puentes**, con alambre aislado y bien pegado a la placa. Luego las piezas bajas, y al
   final los conectores, C1 y el LM2596.

Diferencias con la versión de 2 capas:
- **U2 (AMS1117)** se suelda del lado del cobre, porque es SMD.
- **J1 y J2** (los zócalos de la ESP32-CAM) también van del lado del cobre, pero ahí está su cuerpo de
  plástico. Hay que meter la tira desde abajo, subir el plástico unos 2 mm por los pines, soldar del lado del
  cobre y volver a bajar el plástico.
- Las pistas son de 0.6 mm o más y las separaciones de 0.3 mm o más. Si el planchado sale con puentes de
  tóner entre pistas, separarlas con un cúter antes de atacar.

## Regenerar desde los scripts

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" scripts\build_board.py
python scripts\route.py
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" scripts\apply_routes.py
```

`build_board.py` ubica las piezas y define las conexiones; `route.py` (Python con numpy) traza las pistas;
`apply_routes.py` las carga y rellena los planos de GND. Luego se corre el DRC y se exportan los Gerber
con `kicad-cli`.

Para la versión de una cara se pone `$env:MURDOCK_1CARA = "1"` antes de los mismos tres comandos. El
ruteador prueba un orden distinto según `MURDOCK_SEED` (0, 1, 2…), y cada corrida tarda unos 10 minutos.
La placa actual salió con `MURDOCK_SEED=4`. Las pistas van solo rectas o a 45°.
