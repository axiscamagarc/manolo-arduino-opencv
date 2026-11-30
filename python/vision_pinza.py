import cv2
import mediapipe as mp
import serial
import time
import math
import traceback
import faulthandler
from pathlib import Path

from ultralytics import YOLO
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# ==========================================
# CONFIGURACION
# ==========================================

PUERTO_ARDUINO = "COM6"
BAUDIOS = 9600

CAMARA = 1

BASE_DIR = Path(__file__).resolve().parent.parent
MODELO_MANOS = str(BASE_DIR / "models" / "hand_landmarker.task")
MODELO_PERSONAS = "yolo11n.pt"

# Frames consecutivos que un dedo debe cambiar de estado
# antes de confirmarlo (evita parpadeos)
FRAMES_CONFIRMACION = 3

# Orden de dedos (el mismo que usa el Arduino: pines 2,3,4,5,6)
NOMBRES = ["Pulgar", "Indice", "Medio", "Anular", "Menique"]


# ==========================================
# CONEXION CON ARDUINO
# ==========================================

try:

    arduino = serial.Serial(
        PUERTO_ARDUINO,
        BAUDIOS,
        timeout=1,
        write_timeout=1
    )

    time.sleep(2)

    print("Arduino conectado correctamente")

except serial.SerialException as error:

    print("Error al conectar con Arduino:", error)
    exit()


# ==========================================
# CARGAR MODELOS
# ==========================================

print("Cargando modelo de manos...")

base_options = python.BaseOptions(
    model_asset_path=MODELO_MANOS
)

opciones = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.6,
    min_hand_presence_confidence=0.6,
    min_tracking_confidence=0.6
)

detector_manos = vision.HandLandmarker.create_from_options(opciones)

print("Cargando modelo de personas...")

detector_personas = YOLO(MODELO_PERSONAS)

print("Modelos cargados correctamente")


# ==========================================
# ENVIO DE ORDENES AL ARDUINO
# ==========================================

def enviar(comando):

    try:
        arduino.write((comando + "\n").encode())
    except serial.SerialException as error:
        print("\nSe perdio la comunicacion con Arduino:", error)
        exit()


# ==========================================
# DETECCION DE CADA DEDO
# ==========================================

def distancia(a, b, ancho, alto):
    # Distancia en pixeles (x e y normalizados tienen escalas distintas)
    return math.hypot((a.x - b.x) * ancho, (a.y - b.y) * alto)


def dedos_extendidos(puntos, ancho, alto):
    """
    Devuelve [pulgar, indice, medio, anular, menique] con True si el
    dedo esta extendido. No depende de la orientacion de la mano.
    """

    muneca = puntos[0]
    estados = []

    # Pulgar: la punta (4) esta mas lejos de la base del menique (17)
    # que la articulacion IP (3) cuando esta extendido.
    base_menique = puntos[17]

    estados.append(
        distancia(puntos[4], base_menique, ancho, alto)
        > distancia(puntos[3], base_menique, ancho, alto)
    )

    # Resto: la punta esta mas lejos de la muneca que la articulacion PIP
    # cuando el dedo esta extendido.
    for punta, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:

        estados.append(
            distancia(puntos[punta], muneca, ancho, alto)
            > distancia(puntos[pip], muneca, ancho, alto)
        )

    return estados


# ==========================================
# CONEXIONES ENTRE PUNTOS DE LA MANO
# ==========================================

conexiones = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17)
]


# ==========================================
# ABRIR CAMARA
# ==========================================

camara = cv2.VideoCapture(CAMARA)

if not camara.isOpened():

    print("No se pudo abrir la camara")

    detector_manos.close()
    arduino.close()

    exit()


# ==========================================
# VARIABLES DE CONTROL
# ==========================================

contador_frames = 0

estado_confirmado = [False] * 5      # estado estable de cada dedo
contador_cambio = [0] * 5            # frames seguidos en desacuerdo
ultimo_enviado = None                # ultimo vector enviado al Arduino

saludando = False                    # muneca moviendose (tecla S)

personas_detectadas = []

print("Sistema de vision artificial iniciado")
print("Cada dedo de tu mano controla un servo (pines 2-6)")
print("S = iniciar/detener saludo de muneca | Q = salir")


# ==========================================
# BUCLE PRINCIPAL
# ==========================================

try:

    faulthandler.enable()

    while True:

        correcto, imagen = camara.read()

        if not correcto:
            print("Error al capturar imagen")
            break

        contador_frames += 1

        imagen = cv2.flip(imagen, 1)

        alto, ancho, _ = imagen.shape

        imagen_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)

        # ==================================
        # DETECTAR MANO
        # ==================================

        imagen_mp = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=imagen_rgb
        )

        tiempo_actual = time.monotonic_ns() // 1000000

        resultado = detector_manos.detect_for_video(
            imagen_mp,
            tiempo_actual
        )

        if resultado.hand_landmarks:

            puntos = resultado.hand_landmarks[0]

            # Dibujar puntos y conexiones
            for punto in puntos:
                cv2.circle(
                    imagen,
                    (int(punto.x * ancho), int(punto.y * alto)),
                    4, (0, 255, 0), -1
                )

            for inicio, fin in conexiones:
                cv2.line(
                    imagen,
                    (int(puntos[inicio].x * ancho), int(puntos[inicio].y * alto)),
                    (int(puntos[fin].x * ancho), int(puntos[fin].y * alto)),
                    (255, 0, 0), 2
                )

            # ==============================
            # ESTADO DE CADA DEDO (con anti-parpadeo)
            # ==============================

            crudo = dedos_extendidos(puntos, ancho, alto)

            for i in range(5):

                if crudo[i] == estado_confirmado[i]:
                    contador_cambio[i] = 0

                else:
                    contador_cambio[i] += 1

                    if contador_cambio[i] >= FRAMES_CONFIRMACION:
                        estado_confirmado[i] = crudo[i]
                        contador_cambio[i] = 0

            # Enviar solo si cambio algun dedo: "D" + 5 digitos (1 = abierto)
            comando = "D" + "".join(
                "1" if e else "0" for e in estado_confirmado
            )

            if comando != ultimo_enviado:

                enviar(comando)
                ultimo_enviado = comando

                abiertos = [
                    NOMBRES[i] for i in range(5) if estado_confirmado[i]
                ]
                print("ORDEN:", comando, "| abiertos:", abiertos or "ninguno")

        # Mostrar estado de cada dedo en pantalla
        for i in range(5):

            color = (0, 255, 0) if estado_confirmado[i] else (0, 0, 255)

            cv2.putText(
                imagen,
                NOMBRES[i] + ": " + ("ABIERTO" if estado_confirmado[i] else "CERRADO"),
                (20, 30 + i * 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )

        # ==================================
        # DETECTAR PERSONAS CON YOLO
        # ==================================

        if contador_frames % 5 == 0:

            resultados_personas = detector_personas.predict(
                imagen,
                classes=[0],
                conf=0.45,
                imgsz=416,
                verbose=False
            )

            personas_detectadas = []

            for caja in resultados_personas[0].boxes:

                x1, y1, x2, y2 = map(
                    int,
                    caja.xyxy[0].cpu().numpy()
                )

                personas_detectadas.append((x1, y1, x2, y2))

        for x1, y1, x2, y2 in personas_detectadas:

            cv2.rectangle(imagen, (x1, y1), (x2, y2), (0, 0, 255), 2)

            cv2.putText(
                imagen, "PERSONA", (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2
            )

        cv2.putText(
            imagen,
            "Personas detectadas: " + str(len(personas_detectadas)),
            (20, alto - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

        if saludando:

            cv2.putText(
                imagen, "SALUDANDO", (20, 30 + 5 * 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
            )

        # ==================================
        # MOSTRAR Y LEER TECLADO
        # ==================================

        cv2.imshow("VISION ARTIFICIAL - PINZA ROBOTICA", imagen)

        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord('q'):
            break

        elif tecla == ord('s'):

            saludando = not saludando
            enviar("S" if saludando else "T")
            print("ORDEN:", "INICIAR SALUDO" if saludando else "DETENER SALUDO")


except Exception:

    print("\n" + "=" * 50)
    print("EL PROGRAMA CRASHEO. Stack trace:")
    print("=" * 50)
    traceback.print_exc()
    print("=" * 50)
    print("Dedos confirmados:", estado_confirmado)
    print("Ultimo comando enviado:", ultimo_enviado)


finally:

    try:
        camara.release()
    except Exception:
        pass

    cv2.destroyAllWindows()

    try:
        arduino.write(b"T\n")
    except Exception:
        pass

    try:
        arduino.close()
    except Exception:
        pass

    try:
        detector_manos.close()
    except Exception:
        pass

    print("Sistema detenido")
