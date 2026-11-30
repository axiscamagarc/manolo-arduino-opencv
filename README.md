<div align="center">

<img src="media/mano-robot-frontal.jpeg" alt="Mano robótica Manolo impresa en 3D" width="240">

<h1>Manolo</h1>

<h3>Una mano robótica que copia tus gestos en tiempo real</h3>

<p>
  <img alt="Python 78%" src="https://img.shields.io/badge/Python-78%25-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Arduino C++ 22%" src="https://img.shields.io/badge/Arduino_C%2B%2B-22%25-00979D?style=for-the-badge&logo=arduino&logoColor=white">
  <img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white">
  <img alt="MediaPipe" src="https://img.shields.io/badge/MediaPipe-Hand_Landmarker-0097A7?style=for-the-badge&logo=mediapipe&logoColor=white">
</p>
<p>
  <img alt="YOLO11" src="https://img.shields.io/badge/YOLO11-nano-7B61FF?style=for-the-badge">
  <img alt="Arduino UNO" src="https://img.shields.io/badge/Arduino-UNO-00979D?style=for-the-badge&logo=arduino&logoColor=white">
  <img alt="Licencia GPL-3.0" src="https://img.shields.io/badge/Licencia-GPL--3.0-3DA639?style=for-the-badge&logo=gnu&logoColor=white">
  <img alt="Estado" src="https://img.shields.io/badge/Estado-prototipo_funcional-success?style=for-the-badge">
</p>

<p><b>5 dedos · 6 servos · 21 landmarks · una sola cámara web</b></p>

</div>

> **En una frase:** una cámara observa tu mano, MediaPipe extrae 21 puntos, Python decide qué dedos están abiertos y un Arduino UNO mueve cinco servos —más la muñeca— para imitarte.

**Manolo** es un prototipo de mano robótica impresa en 3D. No necesita guantes, sensores en los dedos ni marcadores: toda la información sale de una cámara web. El procesamiento pesado ocurre en la computadora y el Arduino se encarga del control en tiempo real de los servomotores.

<details open>
<summary><b>📚 Índice</b></summary>

- [Demo](#demo)
- [Qué es Manolo](#que-es-manolo)
- [Arquitectura general](#arquitectura)
- [Visión artificial, paso a paso](#vision)
- [Del PC al Arduino: protocolo serial](#protocolo)
- [Firmware del Arduino](#firmware)
- [Hardware y mecánica](#hardware)
- [Estructura del repositorio](#estructura)
- [Instalación y uso](#instalacion)
- [Configuración rápida](#configuracion)
- [Decisiones técnicas y por qué](#decisiones)
- [Rendimiento y límites](#rendimiento)
- [Solución de problemas](#problemas)
- [Distribución del código](#codigo)
- [Roadmap](#roadmap)
- [Créditos y licencia](#creditos)

</details>

---

<a name="demo"></a>

## 🎬 Demo

<p align="center">
  <a href="media/demo-manolo.mp4" title="Ver el video completo">
    <img src="media/demo-manolo.gif" alt="Manolo replicando los gestos de una persona: mano abierta, puño y gesto de paz" width="680">
  </a>
</p>

<p align="center">
  <a href="media/demo-manolo.mp4"><b>▶ Ver el video completo en MP4 (32 s)</b></a>
</p>

En la demostración se ve el ciclo completo funcionando:

1. **Mano abierta** → los cinco dedos de Manolo se abren.
2. **Puño** → los cinco dedos se cierran.
3. **Gesto de paz** → solo los dedos correspondientes permanecen extendidos.
4. **Monitor** → la ventana de visión muestra los landmarks, las etiquetas `ABIERTO`/`CERRADO`, la caja de YOLO y el conteo de personas.

La persona y la mano robótica están una al lado de la otra para que se pueda comparar el movimiento en vivo. El video no está acelerado: la velocidad de los servos es la configuración real del prototipo.

---

<a name="que-es-manolo"></a>

## 🧠 Qué es Manolo

Manolo es un sistema de **teleoperación sin contacto**. La mano humana es el controlador y la mano impresa en 3D es el actuador. El proyecto combina tres mundos que normalmente se estudian por separado:

| Área | Qué aporta |
|---|---|
| **Visión artificial** | Detecta la mano, sus 21 puntos y la presencia de personas. |
| **Comunicación serial** | Traduce una decisión de software en comandos que el Arduino entiende. |
| **Robótica / electrónica** | Convierte comandos en movimiento físico suave y seguro de seis servomotores. |

### Objetivos de diseño

- **Sin hardware sobre la mano.** La entrada es una cámara común; no hay guantes, flexómetros ni acelerómetros.
- **Bajo costo.** Un Arduino UNO, servos de hobby, impresión 3D y una PC con webcam.
- **Tiempo real.** La detección y la comunicación corren en un bucle continuo.
- **Movimiento seguro.** Los dedos no saltan de golpe: se interpolan grado a grado para reducir picos de corriente.
- **Código entendible.** Dos archivos principales, con nombres y comentarios en español, pensados para aprender y modificar.

### Reparto de responsabilidades

La decisión más importante del proyecto es **separar la visión del control físico**:

| Computadora (Python) | Arduino UNO (C++) |
|---|---|
| Captura y preprocesa la imagen. | Recibe comandos por serial. |
| Ejecuta MediaPipe y YOLO. | Mantiene la posición objetivo de cada servo. |
| Decide qué dedos están abiertos. | Genera los pulsos PWM. |
| Aplica el filtro de confirmación. | Interpola el movimiento. |
| Muestra la interfaz en pantalla. | Controla el saludo de la muñeca. |

Esto permite usar modelos de aprendizaje profundo sin cargar al microcontrolador y, al mismo tiempo, mantener un control determinista del movimiento. El Arduino no necesita saber nada de imágenes: solo recibe cinco bits y dos comandos de muñeca.

---

<a name="arquitectura"></a>

## 🏗️ Arquitectura general

```mermaid
flowchart TD
    CAM["Cámara web<br/>índice 1"] --> PY["Python + OpenCV<br/>captura y espejo"]
    PY --> MP["MediaPipe<br/>Hand Landmarker"]
    PY --> YOLO["YOLO11n<br/>cada 5 frames"]

    MP --> LM["21 landmarks<br/>normalizados"]
    LM --> HEUR["Heurística por dedo<br/>abierto / cerrado"]
    HEUR --> DEB["Confirmación temporal<br/>3 frames"]
    DEB --> CMD["Comando D10110<br/>solo si cambia"]

    CMD -->|"USB serial · 9600 baudios"| ARD["Arduino UNO"]
    ARD --> SERVOS["5 servos de dedos<br/>+ 1 servo de muñeca"]

    YOLO --> UI["Overlay en pantalla<br/>cajas y conteo"]
    MP --> UI
    DEB --> UI
```

El flujo de datos se puede leer de arriba hacia abajo:

1. La cámara entrega un frame en formato BGR.
2. OpenCV lo espeja y lo convierte a RGB.
3. MediaPipe devuelve 21 puntos de la mano.
4. Una heurística geométrica convierte esos puntos en cinco booleanos.
5. Un filtro de confirmación elimina parpadeos.
6. Si el vector cambió, se envía un comando ASCII por USB.
7. El Arduino interpola los servos hacia las nuevas posiciones.
8. YOLO, en paralelo lógico, detecta personas cada cinco frames para la interfaz.

### Secuencia de una interacción

```mermaid
sequenceDiagram
    autonumber
    participant C as Cámara
    participant P as Python
    participant M as MediaPipe
    participant A as Arduino
    participant S as Servos

    C->>P: frame BGR
    P->>P: espejo + BGR → RGB
    P->>M: imagen + timestamp
    M-->>P: 21 landmarks
    P->>P: estados + confirmación (3 frames)
    P->>A: "D10110" (solo si cambió)
    A->>A: interpola 1° cada 10 ms
    A->>S: pulsos PWM
    S-->>A: movimiento físico
```

---

<a name="vision"></a>

## 👁️ Visión artificial, paso a paso

El archivo [`python/vision_pinza.py`](python/vision_pinza.py) contiene todo el pipeline. Estos son los bloques que lo componen.

### 1. Captura y preprocesado

```python
camara = cv2.VideoCapture(CAMARA)          # CAMARA = 1
correcto, imagen = camara.read()
imagen = cv2.flip(imagen, 1)               # efecto espejo
imagen_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
```

- **`CAMARA = 1`** selecciona la segunda cámara del sistema (la webcam externa suele aparecer como `1`; la integrada suele ser `0`).
- **`cv2.flip(..., 1)`** invierte la imagen horizontalmente. Así, cuando mueves la mano a la derecha, en la pantalla también se mueve a la derecha: la interacción se siente natural.
- **BGR → RGB** es obligatorio porque OpenCV trabaja en BGR y MediaPipe espera RGB.

### 2. Los 21 puntos de la mano

MediaPipe entrega 21 *landmarks* por mano. Cada punto tiene coordenadas normalizadas `x` e `y` entre 0 y 1, más una coordenada `z` relativa. El código usa `num_hands=1`, por lo que solo procesa la primera mano detectada.

| ID | Punto | Uso en el proyecto |
|---:|---|---|
| 0 | Muñeca | Referencia para medir los dedos |
| 3 | Articulación IP del pulgar | Comparación del pulgar |
| 4 | Punta del pulgar | Comparación del pulgar |
| 6 | PIP del índice | Referencia del índice |
| 8 | Punta del índice | Estado del índice |
| 10 | PIP del medio | Referencia del medio |
| 12 | Punta del medio | Estado del medio |
| 14 | PIP del anular | Referencia del anular |
| 16 | Punta del anular | Estado del anular |
| 17 | Base del meñique | Referencia para el pulgar |
| 18 | PIP del meñique | Referencia del meñique |
| 20 | Punta del meñique | Estado del meñique |

El modelo se ejecuta en **modo VIDEO**, no en modo imagen suelta:

```python
opciones = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.6,
    min_hand_presence_confidence=0.6,
    min_tracking_confidence=0.6
)
```

El modo VIDEO permite que MediaPipe use información temporal entre frames. Eso hace que el seguimiento sea más estable que detectar la mano desde cero en cada imagen.

### 3. De 21 puntos a 5 bits: la heurística

El programa no usa un clasificador entrenado para los dedos. Usa una regla geométrica muy simple y, sorprendentemente, robusta a la rotación de la mano.

Primero calcula distancias en **píxeles reales**. Las coordenadas de MediaPipe están normalizadas, pero `x` se normaliza respecto al ancho y `y` respecto al alto; por eso hay que multiplicar cada diferencia por su dimensión:

```python
def distancia(a, b, ancho, alto):
    return math.hypot(
        (a.x - b.x) * ancho,
        (a.y - b.y) * alto
    )
```

#### Pulgar

```python
distancia(puntos[4], puntos[17]) > distancia(puntos[3], puntos[17])
```

Cuando el pulgar está extendido, la punta (`4`) se aleja de la base del meñique (`17`) más de lo que está la articulación IP (`3`). Cuando está recogido, la punta se acerca a la palma y la desigualdad se invierte.

#### Resto de los dedos

```python
for punta, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:
    distancia(puntos[punta], muneca) > distancia(puntos[pip], muneca)
```

Un dedo extendido aleja su punta de la muñeca más que su articulación PIP. Cuando el dedo se dobla, la punta vuelve hacia la palma y termina más cerca de la muñeca que la PIP.

**¿Por qué esta regla y no ángulos?** Porque no depende de que la mano esté vertical, horizontal o inclinada. Solo compara distancias relativas al propio cuerpo de la mano. Además, es interpretable y no requiere recolectar un dataset ni entrenar un modelo.

<p align="center">
  <img src="media/vision-mano-abierta.png" alt="Detección de mano abierta con los cinco dedos marcados como ABIERTO" width="620">
</p>

<p align="center"><sub><b>Mano abierta.</b> Los cinco estados se confirman como <code>ABIERTO</code> (verde). La caja roja y el contador inferior son la detección de personas con YOLO.</sub></p>

<p align="center">
  <img src="media/vision-gesto-pinza.png" alt="Detección de un gesto con estados independientes por dedo" width="620">
</p>

<p align="center"><sub><b>Estados independientes.</b> Cada dedo tiene su propia etiqueta: verde si está abierto, rojo si está cerrado. El sistema no clasifica el gesto completo, sino la combinación de cinco estados.</sub></p>

### 4. Antiparpadeo: confirmar antes de mover

Una detección aislada puede fallar durante un frame por sombras, movimiento o mala visibilidad. Si se enviara cada cambio inmediatamente, los servos vibrarían sin parar. Para evitarlo, el código exige que un dedo cambie durante **3 frames consecutivos** antes de aceptar el nuevo estado:

```python
FRAMES_CONFIRMACION = 3

if crudo[i] == estado_confirmado[i]:
    contador_cambio[i] = 0
else:
    contador_cambio[i] += 1
    if contador_cambio[i] >= FRAMES_CONFIRMACION:
        estado_confirmado[i] = crudo[i]
        contador_cambio[i] = 0
```

Esto es un **debounce temporal**. A 30 FPS, tres frames son unos 100 ms de latencia adicional: suficiente para eliminar parpadeos sin que el usuario sienta un retraso molesto.

### 5. Enviar solo cuando cambia algo

El vector de estados se convierte en una cadena de seis caracteres:

```python
comando = "D" + "".join("1" if e else "0" for e in estado_confirmado)
```

Por ejemplo, `D10110` significa:

| Dedo | Pulgar | Índice | Medio | Anular | Meñique |
|---|:---:|:---:|:---:|:---:|:---:|
| Valor | 1 | 0 | 1 | 1 | 0 |
| Estado | Abierto | Cerrado | Abierto | Abierto | Cerrado |

El envío se hace únicamente si el comando es distinto del último enviado:

```python
if comando != ultimo_enviado:
    enviar(comando)
    ultimo_enviado = comando
```

Esto reduce el tráfico serial, evita que el Arduino repita trabajo y disminuye el ruido en los servos. Si la mano desaparece de la escena, no se envía nada y la mano robótica conserva la última posición.

### 6. YOLO11n: detectar personas

Además de la mano, el programa usa **YOLO11n** de Ultralytics para detectar personas. Es una función secundaria, pensada para demostrar que el pipeline puede ejecutar dos modelos en la misma escena.

```python
if contador_frames % 5 == 0:
    resultados_personas = detector_personas.predict(
        imagen,
        classes=[0],      # clase 0 de COCO = persona
        conf=0.45,
        imgsz=416,
        verbose=False
    )
```

Decisiones importantes:

- **Cada 5 frames:** la detección de personas no necesita la misma frecuencia que el seguimiento de la mano. Ejecutarla cada cinco frames ahorra CPU y mantiene fluida la ventana.
- **`classes=[0]`:** solo interesa la clase “persona” del dataset COCO.
- **`imgsz=416`:** reduce la resolución de inferencia para ganar velocidad.
- **Cajas cacheadas:** entre inferencias se siguen dibujando las últimas cajas detectadas, por eso no parpadean.

<p align="center">
  <a href="media/demo-manolo.mp4" title="Ver el video completo">
    <img src="media/demo-vision.gif" alt="Interfaz de visión artificial mostrando landmarks, etiquetas y detección de personas" width="620">
  </a>
</p>

<p align="center"><sub><b>Interfaz en vivo.</b> Landmarks y etiquetas de dedos se actualizan en cada frame; las cajas de personas y el contador se actualizan cada cinco frames.</sub></p>

### 7. Interfaz de depuración

La ventana de OpenCV muestra:

- Los 21 puntos de la mano y las conexiones entre ellos.
- El estado confirmado de cada dedo, en verde (`ABIERTO`) o rojo (`CERRADO`).
- La caja y el conteo de personas detectadas por YOLO.
- Un aviso `SALUDANDO` cuando la muñeca está en modo oscilación.

Es una interfaz pensada para depurar: permite ver exactamente qué está decidiendo el sistema antes de que el movimiento llegue al hardware.

---

<a name="protocolo"></a>

## 🔌 Del PC al Arduino: protocolo serial

La comunicación es ASCII, con comandos terminados en `\n`. Es deliberadamente simple para poder probarla desde el Monitor Serial del IDE de Arduino.

| Comando | Formato | Significado | Ejemplo |
|---|---|---|---|
| **D** | `D` + 5 caracteres | Estado de los dedos, en orden pulgar → meñique. `1` = abierto, `0` = cerrado. | `D10110` |
| **O** | `O` | Abre todos los dedos. | `O` |
| **C** | `C` | Cierra todos los dedos. | `C` |
| **S** | `S` | Inicia el saludo oscilante de la muñeca. | `S` |
| **T** | `T` | Detiene el saludo y lleva la muñeca a la posición derecha. | `T` |

Notas del protocolo:

- **El programa de Python usa `D`, `S` y `T`.** Los comandos `O` y `C` existen en el firmware para pruebas manuales.
- **`\r` se ignora.** El parser acepta tanto `\n` como `\r\n`.
- **Buffer de 16 bytes.** Suficiente para el comando más largo (`D` + 5 dígitos + terminador).
- **9600 baudios.** A esa velocidad se transmiten unos 960 bytes por segundo. Un comando de 7 bytes tarda menos de 8 ms; incluso enviando un cambio por frame sobraría ancho de banda. Se eligió 9600 por robustez y compatibilidad, no por necesidad de velocidad.
- **Solo se envía cuando cambia el vector.** No hay streaming continuo de estados.

### ¿Por qué ASCII y no binario?

Porque el proyecto es didáctico. Un comando como `D10110` se puede leer, escribir y depurar a mano desde el Monitor Serial. La sobrecarga frente a un protocolo binario es irrelevante a esta escala. Si el proyecto creciera, un formato binario o un protocolo con checksum sería el siguiente paso.

---

<a name="firmware"></a>

## ⚙️ Firmware del Arduino

El firmware está en [`arduino/manoRobot/manoRobot.ino`](arduino/manoRobot/manoRobot.ino). Su trabajo es recibir comandos, mantener una posición objetivo por servo y mover los servos sin bloquear el programa.

### Mapa de pines

| Servo | Dedo | Pin Arduino |
|---|---|---:|
| 1 | Pulgar | 2 |
| 2 | Índice | 3 |
| 3 | Medio | 4 |
| 4 | Anular | 5 |
| 5 | Meñique | 6 |
| 6 | Muñeca | 9 |

Los pines 2 a 6 controlan los dedos y el pin 9 controla la muñeca. La librería `Servo` de Arduino no necesita PWM hardware: genera los pulsos por software. En un UNO eso ocupa el Timer1 y deshabilita `analogWrite()` en los pines 9 y 10, pero no afecta a este proyecto porque allí solo hay un servo.

### Calibración de ángulos

```cpp
const int DEDO_ABIERTO[5] = {90, 90, 90, 90, 90};
const int DEDO_CERRADO[5] = {-10, -15, -15, -15, -15};

const int MUNECA_IZQ = 120;
const int MUNECA_DER = 60;
```

Estos valores son un **punto de partida**, no una verdad absoluta. Dependen de cómo esté montado el cuerno del servo, de la longitud del tendón y de los topes mecánicos de cada dedo. Si un dedo se mueve al revés, intercambia sus valores de abierto y cerrado. Si fuerza demasiado, acerca el valor al rango seguro.

> **Detalle importante:** la librería `Servo` recorta los valores fuera de 0–180°. Los valores negativos de `DEDO_CERRADO` se interpretan como 0°. Están puestos así a propósito para buscar el tope mecánico; ajústalos a tu mecanismo.

### Movimiento no bloqueante

El corazón del firmware es `moverDedos()`:

```cpp
void moverDedos() {
  if (millis() - ultimoPaso < MS_POR_GRADO) return;
  ultimoPaso = millis();

  for (int n = 0; n < 5; n++) {
    if (posActual[n] != posObjetivo[n]) {
      posActual[n] += (posObjetivo[n] > posActual[n]) ? 1 : -1;
      dedos[n].write(posActual[n]);
    }
  }
}
```

Cada 10 ms, cada dedo avanza **un grado** hacia su objetivo. No hay `delay()` bloqueante. Así el Arduino puede seguir leyendo el puerto serial y moviendo la muñeca mientras los dedos viajan.

**¿Por qué no escribir directamente el ángulo objetivo?** Porque un servo que salta de 0° a 90° de golpe consume mucha más corriente, hace ruido y somete la mecánica a un golpe. La interpolación reparte el movimiento en el tiempo: más suave, más silencioso y con menos picos de corriente.

Con `MS_POR_GRADO = 10`, la velocidad teórica es de 100° por segundo. Un recorrido completo de 100° tarda aproximadamente un segundo. Es lento a propósito: el objetivo es que la mano se vea natural y que la fuente de alimentación no sufra.

### Arranque escalonado

```cpp
for (int n = 0; n < 5; n++) {
  posActual[n] = DEDO_CERRADO[n];
  posObjetivo[n] = DEDO_CERRADO[n];
  dedos[n].attach(PIN_DEDOS[n]);
  dedos[n].write(DEDO_CERRADO[n]);
  delay(150);
}
```

Cada servo se conecta con 150 ms de diferencia. Esto evita que los seis servos arranquen exactamente al mismo tiempo y produzcan un pico de corriente que reinicie el Arduino. Es una precaución especialmente importante si la alimentación es ajustada.

### Saludo de muñeca

```cpp
void saludar() {
  if (!saludando) return;
  if (millis() - ultimoSaludo < MS_SALUDO) return;
  ultimoSaludo = millis();

  munecaIzquierda = !munecaIzquierda;
  muneca.write(munecaIzquierda ? MUNECA_IZQ : MUNECA_DER);
}
```

Mientras `saludando` esté activo, la muñeca alterna entre 120° y 60° cada 500 ms. La tecla `S` de la interfaz activa o desactiva este modo; al desactivarlo se envía `T`, que devuelve la muñeca a 60°.

### Parser serial

```cpp
void leerSerial() {
  while (Serial.available() > 0) {
    char c = Serial.read();

    if (c == '\n') {
      linea[largo] = '\0';
      if (largo > 0) procesarLinea();
      largo = 0;
    }
    else if (c != '\r' && largo < sizeof(linea) - 1) {
      linea[largo++] = c;
    }
  }
}
```

El parser acumula caracteres hasta un salto de línea, ignora `\r` y protege el buffer. Para `D` exige exactamente seis caracteres: la letra más cinco dígitos.

---

<a name="hardware"></a>

## 🖨️ Hardware y mecánica

### Lista de materiales

| Componente | Cantidad | Función |
|---|---:|---|
| Arduino UNO (o compatible) | 1 | Controla los servos y recibe comandos por USB. |
| Servomotores de hobby | 6 | Cinco para los dedos, uno para la muñeca. |
| Fuente externa de 5–6 V | 1 | Alimenta los servos; **no** se toman del pin 5V del Arduino. |
| Mano impresa en 3D | 1 | Estructura, falanges, base y soportes de servos. |
| Cámara web USB | 1 | Entrada del sistema de visión. |
| Cables Dupont / protoboard | — | Señal, alimentación y puesta a tierra común. |
| Hilos o tendones | 5 | Transmiten el movimiento de cada servo a su dedo. |
| Cuernos, poleas y tornillería | — | Acoplan los servos al mecanismo. |
| PC con Python | 1 | Ejecuta OpenCV, MediaPipe y YOLO. |

### Advertencia de alimentación

> **No alimentes los seis servos desde el pin `5V` del Arduino.** Los servos pueden consumir cientos de miliamperios cada uno, y los picos de arranque superan ampliamente lo que entrega el regulador de la placa. El resultado típico es un reinicio del Arduino, movimiento errático o daño al regulador.
>
> Usa una **fuente externa de 5–6 V** con capacidad de al menos 2–3 A, conecta todos los **GND en común** con el Arduino y lleva solo la **señal** de cada servo a los pines 2–6 y 9. Un capacitor de 470–1000 µF entre `+` y `GND` de la fuente ayuda a absorber los picos.

<p align="center">
  <img src="media/arduino-uno-cableado.jpeg" alt="Arduino UNO conectado a una protoboard con cables de señal y alimentación" width="420">
</p>

<p align="center"><sub><b>Electrónica.</b> Arduino UNO, protoboard y cableado de señal. En la instalación final los servos se alimentan desde una fuente externa, con el GND común.</sub></p>

### Mecánica: servos en la base, tendones en la mano

Los seis servos viven en la base, no dentro de los dedos. Los cinco servos de los dedos tiran de tendones que recorren la mano y mueven las falanges; el sexto mueve la muñeca. Las poleas y cuernos impresos en naranja guían el recorrido.

Esta arquitectura tiene ventajas claras:

- **Menos peso en la mano.** La masa que se mueve está concentrada en la base.
- **Centro de gravedad bajo.** La mano es más estable y no vuelca con facilidad.
- **Servos más grandes.** Al no tener que caber dentro de un dedo, se pueden usar motores con más torque.
- **Mantenimiento más simple.** Cambiar un servo no requiere desarmar toda la mano.

La contrapartida es que los tendones introducen fricción, elasticidad y desgaste. Por eso la calibración de cada dedo es individual: no todos necesitan el mismo ángulo para cerrar completamente.

<p align="center">
  <img src="media/mano-robot-interior.jpeg" alt="Vista posterior de la mano robótica: servos, poleas y tendones" width="420">
</p>

<p align="center"><sub><b>Interior de Manolo.</b> Se ven los servos montados en la base, los cuernos naranjas y el recorrido de los tendones hacia los dedos. La estructura gris y las falanges rojas están impresas en 3D.</sub></p>

### Detalles de impresión y ensamble

- Las piezas rojas son las falanges y los acoples; las grises forman la palma, la muñeca y la base.
- Los agujeros de los dedos sirven de guía para el tendón y permiten el giro de las falanges.
- La base tiene espacio para los seis servos y sus cables.
- La muñeca se mueve con un servo independiente; el resto de la mano permanece solidaria a ella.
- Los topes mecánicos y la tensión del tendón son tan importantes como el código: un dedo mal tensado puede parecer “abierto” aunque el servo esté en la posición correcta.

---

<a name="estructura"></a>

## 🗂️ Estructura del repositorio

```text
manolo-arduino-opencv/
├── arduino/
│   └── manoRobot/
│       └── manoRobot.ino      # Firmware del Arduino UNO
├── python/
│   └── vision_pinza.py        # Pipeline de visión artificial
├── models/
│   ├── hand_landmarker.task   # Modelo de manos de MediaPipe
│   └── README.md              # Origen y hash del modelo
├── media/                     # Fotos, GIFs y video de demostración
├── requirements.txt           # Dependencias de Python
├── .gitattributes             # Reglas para GitHub Linguist
├── .gitignore
├── LICENSE
└── README.md
```

Los dos archivos que realmente ejecutan el sistema son `python/vision_pinza.py` y `arduino/manoRobot/manoRobot.ino`. El resto son recursos, dependencias y documentación.

---

<a name="instalacion"></a>

## 🚀 Instalación y uso

### Requisitos

- **Python 3.10–3.12** recomendado (para disponer de wheels de MediaPipe).
- **Arduino IDE** con soporte para Arduino UNO.
- **Cámara web** conectada.
- **Arduino UNO** con el firmware cargado y conectado por USB.
- En Windows, drivers del chip USB de la placa (CH340 o ATmega16U2, según el modelo).

### 1. Clonar el repositorio

```bash
git clone https://github.com/axiscamagarc/manolo-arduino-opencv.git
cd manolo-arduino-opencv
```

### 2. Crear un entorno virtual e instalar dependencias

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

La primera ejecución descargará automáticamente `yolo11n.pt` (unos 5 MB). El modelo de manos ya está incluido en [`models/hand_landmarker.task`](models/hand_landmarker.task); consulta [`models/README.md`](models/README.md) para ver su origen y su hash SHA-256.

### 3. Cargar el firmware en el Arduino

1. Abre `arduino/manoRobot/manoRobot.ino` en Arduino IDE.
2. Selecciona **Arduino UNO** en *Herramientas → Placa*.
3. Selecciona el puerto correcto en *Herramientas → Puerto*.
4. Pulsa **Subir**.
5. Abre el Monitor Serial a **9600 baudios** si quieres probar comandos manualmente. Debe mostrar `Listo` al arrancar.

> **Cierra el Monitor Serial antes de ejecutar Python.** El puerto serial solo puede estar abierto por un programa a la vez. Si el Monitor Serial está abierto, `vision_pinza.py` no podrá conectarse.

### 4. Ajustar el puerto y la cámara

En `python/vision_pinza.py`:

```python
PUERTO_ARDUINO = "COM6"   # Windows: COMx | Linux: /dev/ttyUSB0 | macOS: /dev/cu.usbmodem...
CAMARA = 1                # 0 = cámara integrada, 1 = webcam externa
```

- **Windows:** mira el puerto en el Administrador de dispositivos, sección *Puertos (COM y LPT)*.
- **Linux:** suele ser `/dev/ttyUSB0` o `/dev/ttyACM0`. Si no tienes permiso, agrega tu usuario al grupo `dialout` y vuelve a iniciar sesión:
  ```bash
  sudo usermod -aG dialout $USER
  ```
- **macOS:** suele ser `/dev/cu.usbmodem...` o `/dev/cu.usbserial...`.

### 5. Ejecutar

Desde la raíz del repositorio:

```bash
python python/vision_pinza.py
```

Si todo está bien, verás:

```text
Arduino conectado correctamente
Cargando modelo de manos...
Cargando modelo de personas...
Modelos cargados correctamente
Sistema de vision artificial iniciado
Cada dedo de tu mano controla un servo (pines 2-6)
S = iniciar/detener saludo de muneca | Q = salir
```

La ventana `VISION ARTIFICIAL - PINZA ROBOTICA` mostrará la cámara, los landmarks y el estado de cada dedo.

### Controles

| Tecla | Acción |
|---|---|
| **S** | Inicia o detiene el saludo de la muñeca. |
| **Q** | Sale del programa y libera la cámara y el puerto serial. |

Al salir, el bloque `finally` envía `T`, cierra el puerto, libera la cámara y cierra el modelo de MediaPipe. Es una limpieza importante para no dejar el Arduino en modo saludo ni el puerto bloqueado.

---

<a name="configuracion"></a>

## 🎛️ Configuración rápida

| Constante | Archivo | Valor por defecto | Para qué sirve |
|---|---|---:|---|
| `PUERTO_ARDUINO` | Python | `COM6` | Puerto serial del Arduino. |
| `BAUDIOS` | Python | `9600` | Debe coincidir con `Serial.begin()` del firmware. |
| `CAMARA` | Python | `1` | Índice de la cámara web. |
| `FRAMES_CONFIRMACION` | Python | `3` | Frames consecutivos antes de aceptar un cambio. |
| `num_hands` | Python | `1` | Solo se procesa una mano. |
| `PIN_DEDOS` | Arduino | `{2,3,4,5,6}` | Pines de los cinco dedos. |
| `PIN_MUNECA` | Arduino | `9` | Pin del servo de muñeca. |
| `DEDO_ABIERTO` | Arduino | `{90,90,90,90,90}` | Ángulo de dedo abierto. |
| `DEDO_CERRADO` | Arduino | `{-10,-15,-15,-15,-15}` | Ángulo de dedo cerrado (recortado a 0° por la librería). |
| `MUNECA_IZQ` / `MUNECA_DER` | Arduino | `120` / `60` | Extremos del saludo. |
| `MS_POR_GRADO` | Arduino | `10` | Milisegundos por grado; más alto = más lento y menos corriente. |
| `MS_SALUDO` | Arduino | `500` | Tiempo en cada extremo de la muñeca. |

Si cambias `BAUDIOS` en Python, cambia también `Serial.begin()` en el firmware. Si cambias los pines, actualiza `PIN_DEDOS` y `PIN_MUNECA` en ambos lados del proyecto.

---

<a name="decisiones"></a>

## 🧭 Decisiones técnicas y por qué

Esta sección resume las decisiones que no son obvias y el motivo detrás de cada una.

| Decisión | Por qué |
|---|---|
| **PC para visión + Arduino para actuación** | La PC tiene CPU/GPU para modelos de aprendizaje profundo; el Arduino tiene timing determinista y PWM. Cada plataforma hace lo que mejor sabe hacer. |
| **MediaPipe en lugar de un modelo propio** | Entrega 21 landmarks con seguimiento temporal, funciona en CPU, no requiere dataset y es robusto a rotaciones e iluminación moderada. |
| **Heurística geométrica en lugar de un clasificador de gestos** | Es interpretable, no necesita entrenamiento y se adapta a distintas orientaciones. La limitación es que no entiende gestos complejos; solo mide dedos extendidos. |
| **Confirmación de 3 frames** | Elimina falsos positivos de un solo frame con una latencia mínima. Es más simple que un filtro de Kalman y suficiente para esta aplicación. |
| **Enviar solo cambios** | Menos tráfico serial, menos trabajo para el Arduino y menos vibración en los servos. |
| **Comandos ASCII** | Se pueden leer y probar a mano desde el Monitor Serial. La eficiencia no es crítica a 6 bytes por comando. |
| **Interpolación de 1° cada 10 ms** | Movimiento suave, menos ruido y menos picos de corriente. Un salto directo al ángulo objetivo sería más brusco y exigiría más de la fuente. |
| **Arranque escalonado de servos** | Evita el pico de corriente de conectar seis servos al mismo tiempo. |
| **YOLO cada 5 frames** | La detección de personas es secundaria; ejecutarla en cada frame castigaría los FPS sin aportar información nueva relevante. |
| **Fuente externa para servos** | El regulador del Arduino no puede con la corriente de seis servos. Es la causa más común de reinicios y comportamientos erráticos. |
| **Tendones en lugar de servos en los dedos** | Reduce el peso de la mano y permite servos más grandes en la base, a costa de fricción y necesidad de calibración. |

### ¿Por qué no medir ángulos de las articulaciones?

Se podría calcular el ángulo entre falanges con `atan2`, pero sería más sensible al ruido y a la orientación 3D de la mano. Comparar distancias relativas es más estable con una sola cámara 2D. Para un control continuo de la curvatura, sí tendría sentido calcular ángulos o usar los landmarks 3D; es una mejora natural del proyecto.

### ¿Por qué no usar el modelo de mano para todo?

MediaPipe detecta la mano, no personas. YOLO detecta personas, no landmarks. Son tareas distintas. Ejecutar ambos modelos en el mismo bucle demuestra una arquitectura de visión compuesta, pero cada uno tiene su frecuencia y su costo.

---

<a name="rendimiento"></a>

## 📈 Rendimiento y límites

### Latencia aproximada

| Etapa | Costo |
|---|---|
| Captura de cámara | Depende de la webcam (típicamente 30 FPS). |
| Inferencia de mano (MediaPipe) | Depende de la CPU; en un portátil moderno suele ser el bloque más rápido. |
| Confirmación temporal | 3 frames ≈ 100 ms a 30 FPS. |
| Serial 9600 | Menos de 8 ms por comando. |
| Movimiento del servo | 10 ms por grado; un recorrido de 90° tarda ≈ 0.9 s. |

La latencia total percibida está dominada por la confirmación temporal y por la velocidad mecánica de los servos, no por el serial. Ese es un compromiso consciente: se prioriza estabilidad y suavidad sobre respuesta instantánea.

### Límites conocidos

- **Una sola mano.** `num_hands=1`; no hay soporte para dos manos simultáneas.
- **Cinco estados binarios.** Cada dedo está abierto o cerrado; no se reproduce la curvatura continua.
- **La muñeca no se detecta.** El saludo es una rutina pregrabada, no una copia del ángulo real de la muñeca.
- **Heurística 2D.** Dedos cruzados, pulgar pegado a la palma, oclusiones o manos muy rotadas pueden confundir la comparación de distancias.
- **Iluminación.** Una luz muy dura o muy baja degrada tanto a MediaPipe como a YOLO.
- **YOLO compite por CPU.** En equipos modestos, la detección de personas puede bajar los FPS; se puede ejecutar cada 10 frames o desactivar.
- **Cable USB.** El prototipo está atado a la PC; no es inalámbrico.
- **Sin realimentación.** Los servos no informan su posición real; el firmware asume que llegaron al objetivo.
- **Calibración mecánica.** Tensiones, topes y holguras de la impresión 3D afectan el resultado más de lo que parece.

---

<a name="problemas"></a>

## 🧰 Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Error al conectar con Arduino` | Puerto incorrecto, Monitor Serial abierto o driver ausente. | Verifica `PUERTO_ARDUINO`, cierra el Monitor Serial e instala el driver CH340/ATmega16U2. |
| `No se pudo abrir la camara` | Índice ocupado por otra aplicación. | Cambia `CAMARA` entre `0` y `1`; cierra Zoom/Teams/OBS. |
| Los dedos se mueven al revés | El servo está montado en sentido opuesto. | Intercambia `DEDO_ABIERTO` y `DEDO_CERRADO` de ese dedo. |
| El Arduino se reinicia al mover servos | Alimentación insuficiente o ruido eléctrico. | Usa fuente externa de 5–6 V, GND común y capacitor de desacople. |
| Los dedos tiemblan | Landmarks ruidosos o servos mal alimentados. | Sube `FRAMES_CONFIRMACION`, mejora la luz y revisa la fuente. |
| Un dedo no cierra del todo | Tendón flojo, tope mecánico o ángulo insuficiente. | Ajusta la tensión y el valor de `DEDO_CERRADO`. |
| YOLO no detecta personas | Poca luz, persona parcialmente fuera de cuadro o umbral alto. | Baja `conf` o acerca la persona a la cámara. |
| `ModuleNotFoundError: mediapipe` | Entorno virtual no activado o Python incompatible. | Activa `.venv` y usa Python 3.10–3.12. |
| `Permission denied: '/dev/ttyUSB0'` | Usuario sin permisos de serial en Linux. | `sudo usermod -aG dialout $USER` y reinicia sesión. |
| El programa va lento | CPU saturada por YOLO u otros procesos. | Cambia la inferencia a cada 10 frames, baja `imgsz` o cierra aplicaciones. |
| No aparece la ventana de OpenCV | Instalación `opencv-python-headless`. | Instala `opencv-python` completo. |

---

<a name="codigo"></a>

## 📊 Distribución del código

El repositorio contiene dos archivos fuente principales: el pipeline de visión en **Python** y el firmware en **C++ para Arduino**.

```mermaid
pie showData
    title Distribución del código fuente
    "Python — visión artificial" : 78
    "C++ — firmware Arduino" : 22
```

| Lenguaje | Rol | Archivos | Líneas | Tamaño | Porcentaje |
|---|---|---:|---:|---:|---:|
| **Python** | Captura, MediaPipe, YOLO, lógica y UI | 1 | 400 | ≈ 10.5 KB | **≈ 78%** |
| **C++ (Arduino)** | Parser serial, servos, interpolación y saludo | 1 | 117 | ≈ 2.9 KB | **≈ 22%** |
| **Total** | | **2** | **517** | **≈ 13.4 KB** | **100%** |

<sub>Porcentaje calculado sobre el tamaño de los archivos fuente versionados. GitHub Linguist puede mostrar una cifra ligeramente distinta porque ignora comentarios y líneas vacías.</sub>

---

<a name="roadmap"></a>

## 🗺️ Roadmap

Ideas para llevar el prototipo más lejos:

- [ ] **Curvatura continua:** mapear el ángulo de cada dedo a un ángulo de servo, en lugar de solo abierto/cerrado.
- [ ] **Landmarks 3D:** usar la profundidad de MediaPipe para estimar mejor la pose de la mano.
- [ ] **Dos manos:** aumentar `num_hands` y asignar cada mano a una mano robótica.
- [ ] **Muñeca teleoperada:** detectar la inclinación real de la muñeca con landmarks o un IMU.
- [ ] **Sin cables:** ESP32/Bluetooth o WiFi en lugar de USB.
- [ ] **Realimentación:** sensores de fuerza o corriente para detectar bloqueos y proteger los servos.
- [ ] **PCB propia:** integrar la alimentación, los conectores y el Arduino en una sola placa.
- [ ] **Batería:** fuente portátil con protección y monitoreo.
- [ ] **Inferencia en el borde:** llevar el pipeline a una Raspberry Pi o Jetson para independizarse de la PC.
- [ ] **Grabación y reproducción:** guardar secuencias de gestos y reproducirlas como animaciones.

---

<a name="creditos"></a>

## 🙌 Créditos y licencia

Proyecto desarrollado por [@axiscamagarc](https://github.com/axiscamagarc). La mano robótica, el diseño 3D, el firmware y el pipeline de visión forman parte del mismo prototipo educativo.

Tecnologías utilizadas:

- [OpenCV](https://opencv.org/) para captura, dibujo y ventana de depuración.
- [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) para los 21 landmarks de la mano.
- [Ultralytics YOLO11](https://docs.ultralytics.com/) para la detección de personas.
- [pySerial](https://pyserial.readthedocs.io/) para la comunicación con el Arduino.
- [Arduino](https://www.arduino.cc/) y la librería `Servo` para el control de los actuadores.

Este proyecto se distribuye bajo la licencia **GNU General Public License v3.0**. Consulta el archivo [LICENSE](LICENSE) para los términos completos.

<p align="center"><sub>Hecho con visión artificial, Python y Arduino. Si te sirve, deja una ⭐ al repositorio.</sub></p>
