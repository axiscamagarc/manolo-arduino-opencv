#include <Servo.h>

// ---------- Pines ----------
// Orden: pulgar, indice, medio, anular, menique
const int PIN_DEDOS[5] = {2, 3, 4, 5, 6};
const int PIN_MUNECA = 9;

// ---------- Angulos (ajustalos dedo por dedo a tu mecanica) ----------
// Si un dedo se mueve al reves, intercambia sus valores.
const int DEDO_ABIERTO[5] = {90, 90, 90, 90, 90};
const int DEDO_CERRADO[5] = {-10, -15, -15, -15, -15};

const int MUNECA_IZQ = 120;   // saludar: extremo izquierdo
const int MUNECA_DER = 60;    // saludar: extremo derecho

// ---------- Velocidades ----------
const unsigned long MS_POR_GRADO = 10;   // mas alto = dedos mas lentos y menos corriente
const unsigned long MS_SALUDO = 500;     // tiempo en cada extremo de la muneca

Servo dedos[5];
Servo muneca;

int posActual[5];
int posObjetivo[5];

bool saludando = false;
bool munecaIzquierda = false;

unsigned long ultimoPaso = 0;
unsigned long ultimoSaludo = 0;

char linea[16];
byte largo = 0;

void procesarLinea() {
  // "D10110" -> pulgar, indice, medio, anular, menique (1 = abierto)
  if (linea[0] == 'D' && largo == 6) {
    for (int n = 0; n < 5; n++) {
      posObjetivo[n] = (linea[1 + n] == '1') ? DEDO_ABIERTO[n] : DEDO_CERRADO[n];
    }
  }
  else if (linea[0] == 'O') {
    for (int n = 0; n < 5; n++) posObjetivo[n] = DEDO_ABIERTO[n];
  }
  else if (linea[0] == 'C') {
    for (int n = 0; n < 5; n++) posObjetivo[n] = DEDO_CERRADO[n];
  }
  else if (linea[0] == 'S') {
    saludando = true;
    ultimoSaludo = 0;
  }
  else if (linea[0] == 'T') {
    saludando = false;
    muneca.write(MUNECA_DER);
  }
}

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

// Mueve cada servo 1 grado hacia su objetivo, sin bloquear el programa.
// Asi los dedos no arrancan todos de golpe (menos pico de corriente).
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

void saludar() {
  if (!saludando) return;
  if (millis() - ultimoSaludo < MS_SALUDO) return;
  ultimoSaludo = millis();

  munecaIzquierda = !munecaIzquierda;
  muneca.write(munecaIzquierda ? MUNECA_IZQ : MUNECA_DER);
}

void setup() {
  Serial.begin(9600);

  for (int n = 0; n < 5; n++) {
    posActual[n] = DEDO_CERRADO[n];
    posObjetivo[n] = DEDO_CERRADO[n];
    dedos[n].attach(PIN_DEDOS[n]);
    dedos[n].write(DEDO_CERRADO[n]);
    delay(150);   // arranque escalonado
  }

  muneca.attach(PIN_MUNECA);
  muneca.write(MUNECA_DER);

  Serial.println("Listo");
}

void loop() {
  leerSerial();
  moverDedos();
  saludar();
}