# Pruebas de Huawei Cloud para MURDOCK 2.0

Primer paso del plan (`docs/plan_huawei_ict_2027.md`): comprobar con la cuenta real qué servicios de
Huawei Cloud podemos usar desde Perú y qué tan rápido responden.

## 1. Crear la cuenta (lo hace una persona del equipo)

1. Entrar a **https://www.huaweicloud.com/intl/es-us/** y registrarse en el **sitio internacional**.
   No usar el sitio chino (huaweicloud.com sin `/intl`).
2. Verificar la cuenta. Huawei puede pedir una tarjeta o un documento: eso lo hace el dueño de la cuenta.
3. Revisar si hay ofertas para estudiantes o gratuitas: https://activity.huaweicloud.com/intl/en-us/my_student/index.html
   y preguntar a la Huawei ICT Academy si el concurso da créditos.
4. **Poner una alerta de gasto** (Billing → Cost alerts) de pocos dólares, para que nada se cobre por sorpresa.

## 2. Modelos de lenguaje (MaaS): la prueba más rápida

1. En la consola, ir a **ModelArts Studio (MaaS)**, con la región **AP-Singapore** (es la que figura en la documentación internacional).
2. En **Model Experience** o **Real-Time Inference**, activar los modelos gratis o de prueba que aparezcan,
   ojalá uno que acepte imágenes (un "VL").
3. En **API Key Management**, crear una clave.
4. Crear el archivo `huawei\.env` (ya está en `.gitignore`, **nunca** subirlo):
   ```
   HUAWEI_MAAS_API_KEY=pega_aqui_la_clave
   HUAWEI_MAAS_MODEL=id_del_modelo
   ```
5. Correr:
   ```powershell
   python huawei\prueba_maas.py
   ```
   Si tienes una foto de una vereda, agrega `--imagen ruta\foto.jpg` para probar la visión.

Resultado esperado: la lista de modelos, una respuesta en español con su tiempo y una llamada a
`iniciar_ruta` cuando se le dice "llévame a la Plaza de Armas". Ese tiempo es el que hay que comparar con
Gemini (hoy, alrededor de 1 s).

## 3. ModelArts (entrenar el detector)

Región recomendada para Latinoamérica: **LA-Santiago** (lo dice la FAQ de ModelArts).
Cuando la cuenta esté lista:
1. Crear un bucket en **OBS** (en la misma región) para las fotos.
2. Probar **Data Labeling** con 20 o 30 fotos de veredas y 2 o 3 clases (hueco, poste, escalón).
3. Lanzar un entrenamiento corto de prueba con el algoritmo de detección de objetos que ofrezca la consola
   (o un YOLO propio en un *training job*), y anotar cuánto cuesta por hora la máquina que usa.

Estos pasos se guiarán uno por uno cuando la cuenta exista.

## Pendiente de confirmar con la cuenta

- Qué modelos de MaaS están disponibles en la región internacional y si alguno ve imágenes.
- Si ModelArts está activo en LA-Santiago para nuestra cuenta y qué máquinas de entrenamiento hay (GPU o Ascend).
- El precio por hora del entrenamiento y por millón de tokens.
- Si el servicio de voz (SIS) entiende español. Lo que se encontró dice que solo chino o inglés.
