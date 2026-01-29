// --- НАСТРОЙКИ ПИНОВ ДВИГАТЕЛЕЙ (XY) ---
#define EN_PIN_X 8
#define STEP_PIN_X 9
#define DIR_PIN_X 10
#define EN_PIN_Y 2
#define STEP_PIN_Y 3
#define DIR_PIN_Y 4
// --- ПИНЫ ДЛЯ UART УПРАВЛЕНИЯ TMC2208 ---
#define X_SERIAL_TX 12
#define Y_SERIAL_TX 11
// --- ПИНЫ ДЛЯ СКАНИРОВАНИЯ ---
const int LIGHT_SENSOR_PIN = A0;
// --- ПАРАМЕТРЫ ДВИЖЕНИЯ И РИСОВАНИЯ (Физические координаты/Шаги) ---
int range = 100; // Общая ширина сканируемой области (макс. шаги X)
int offsetX = 0;  // Физическая координата НАЧАЛА (min X, Home position)
long currentPosX = 0; // Текущая физическая координата X
int offsetY = 0;  // Физическая координата НАЧАЛА (min Y, Home position)
long currentPosY = 0; // Текущая физическая координата Y
int microSecondsDelay = 700; // Скорость (меньше = быстрее)
byte DNSC = 1;

// --- ЛЮФТ (в полных шагах мотора) ---
const int BACKLASH_FULL_STEPS = 4; // Настрой один раз под свою механику!
int currentMicrosteps = 32;         // Текущий микрошаг (1/8 → 8)

// --- ПАРАМЕТРЫ СКАНИРОВАНИЯ SLM (Локальные координаты) ---
int SLM_SCAN_POINTS = 50; // Не используется напрямую, но оставлено для совместимости

// --- УПРАВЛЕНИЕ РЕЖИМАМИ И СОСТОЯНИЕМ ---
enum Mode {
  SQUARE,
  POINT,
  SCAN
};
Mode currentMode = SQUARE; // Режим по умолчанию
bool isScanning = false;
bool isHoming = false;

// --- БИБЛИОТЕКИ И ДРАЙВЕРЫ ---
#include <TMCStepper.h>
#include <SoftwareSerial.h>

SoftwareSerial X_SERIAL(-1, X_SERIAL_TX); // RX=-1 (не используется), TX=11
SoftwareSerial Y_SERIAL(-1, Y_SERIAL_TX); // RX=-1, TX=12

TMC2208Stepper driverX(&X_SERIAL, 0); // Адрес по умолчанию = 0
TMC2208Stepper driverY(&Y_SERIAL, 0);

// --- Прототипы функций ---
void setupMotors();
void moveStep(int dirPin, int stepPin, long& currentPos, bool direction, int steps);
void processCommand(String command);
void executeSquare();
void executePoint();
void executeScan();
void serialEvent();

// ====================================================================
// SETUP
// ====================================================================
void setup() {
  Serial.begin(115200);
  setupMotors();
  Serial.println("SLM Controller Ready. Current Mode: SQUARE");
}

void setupMotors() {
  // Инициализация UART для драйверов
  X_SERIAL.begin(115200);
  Y_SERIAL.begin(115200);
  // Инициализация драйверов
  driverX.begin();
  driverY.begin();
  // Настройка микрошага (по умолчанию 1/8 → 8)
  driverX.microsteps(currentMicrosteps);
  driverY.microsteps(currentMicrosteps);
  // Настройка тока (в миллиамперах)
  driverX.rms_current(700);
  driverY.rms_current(700);
  // Пины управления шагами
  pinMode(EN_PIN_X, OUTPUT);
  pinMode(STEP_PIN_X, OUTPUT);
  pinMode(DIR_PIN_X, OUTPUT);
  pinMode(EN_PIN_Y, OUTPUT);
  pinMode(STEP_PIN_Y, OUTPUT);
  pinMode(DIR_PIN_Y, OUTPUT);
  // Включение драйверов (EN активен по низкому уровню)
  digitalWrite(EN_PIN_X, LOW);
  digitalWrite(EN_PIN_Y, LOW);
}

// ====================================================================
// MAIN LOOP
// ====================================================================
void loop() {
  if (isHoming) {
    long targetX = offsetX;
    long targetY = offsetY;
    bool dirX = (targetX > currentPosX);
    long stepsX = abs(targetX - currentPosX);
    if (stepsX > 0) moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, dirX, stepsX);
    bool dirY = (targetY > currentPosY);
    long stepsY = abs(targetY - currentPosY);
    if (stepsY > 0) moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, dirY, stepsY);
    isHoming = false;
    isScanning = false;
    Serial.println("System: Homing finished. Position: (" + String(currentPosX) + "," + String(currentPosY) + ")");
    return;
  }
  if (isScanning && currentMode == SCAN) {
    executeScan();
  }
  if (currentMode == SQUARE) {
    executeSquare();
  }
  if (currentMode == POINT) {
    executePoint();
  }
}

// ====================================================================
// ФУНКЦИИ ДВИЖЕНИЯ
// ====================================================================
void moveStep(int dirPin, int stepPin, long& currentPos, bool direction, int steps) {
  if (steps <= 0) return;
  digitalWrite(dirPin, direction);
  for (int i = 0; i < steps; i++) {
    digitalWrite(stepPin, HIGH);
    delayMicroseconds(microSecondsDelay);
    digitalWrite(stepPin, LOW);
    delayMicroseconds(microSecondsDelay);
  }
  if (direction) {
    currentPos += steps;
  } else {
    currentPos -= steps;
  }
}

// ====================================================================
// РЕЖИМЫ РАБОТЫ
// ====================================================================
void executeSquare() {
  long corners[4][2] = {
    {offsetX, offsetY},
    {offsetX + range, offsetY},
    {offsetX + range, offsetY + range},
    {offsetX, offsetY + range}
  };
  static int cornerIndex = 0;
  long targetX = corners[cornerIndex][0];
  long targetY = corners[cornerIndex][1];
  bool dirX = (targetX > currentPosX);
  long stepsX = abs(targetX - currentPosX);
  moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, dirX, stepsX);
  bool dirY = (targetY > currentPosY);
  long stepsY = abs(targetY - currentPosY);
  moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, dirY, stepsY);
  cornerIndex = (cornerIndex + 1) % 4;
  delay(5);
}

void executePoint() {
  long centerX = offsetX + range / 2;
  long centerY = offsetY + range / 2;
  long stepsX = abs(centerX - currentPosX);
  long stepsY = abs(centerY - currentPosY);
  bool dirX = (centerX > currentPosX);
  bool dirY = (centerY > currentPosY);
  moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, dirX, stepsX);
  moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, dirY, stepsY);
  delay(250);
}

void executeScan() {
  int N = round(range / DNSC);
  if (range % N != 0) {
    Serial.println("Error: Range is not divisible by Resolution N. Cannot scan.");
    isScanning = false;
    Serial.println("SCAN_END");
    return;
  }

  long stepsPerPointX = DNSC;
  long stepsPerPointY = DNSC;
  static int y = 0;

  // === ДИНАМИЧЕСКИЙ РАСЧЁТ ЛЮФТА В МИКРОШАГАХ ===
  int backlashSteps = BACKLASH_FULL_STEPS * currentMicrosteps;

  if (y == 0) {
    Serial.println("SCAN_START:");

    // --- Компенсация люфта по Y (один раз в начале скана) ---
    // Уходим НИЖЕ offsetY, затем поднимаемся к нему (всегда снизу → вверх)
    long backlashTargetY = offsetY - backlashSteps;
    bool dirYBacklash = (backlashTargetY > currentPosY);
    long stepsYBacklash = abs(backlashTargetY - currentPosY);
    moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, dirYBacklash, stepsYBacklash);

    // Движемся вверх к offsetY
    moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, true, backlashSteps);
  }

  // --- Движение к целевой строке Y ---
  long targetY = offsetY + (y * stepsPerPointY);
  if (currentPosY < targetY) {
    // Обычный случай: движемся вверх
    moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, true, targetY - currentPosY);
  } else if (currentPosY > targetY) {
    // Непредвиденная ситуация — компенсируем люфт
    long backlashTargetY = targetY - backlashSteps;
    long stepsDown = currentPosY - backlashTargetY;
    if (stepsDown > 0) moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, false, stepsDown);
    moveStep(DIR_PIN_Y, STEP_PIN_Y, currentPosY, true, backlashSteps);
  }

  // --- Компенсация люфта по X (в начале КАЖДОЙ строки) ---
  long backlashTargetX = offsetX - backlashSteps;
  bool dirXBacklash = (backlashTargetX > currentPosX);
  long stepsXBacklash = abs(backlashTargetX - currentPosX);
  moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, dirXBacklash, stepsXBacklash);

  // Возвращаемся к offsetX (всегда слева → направо)
  moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, true, backlashSteps);

  // --- Сканирование строки ---
  for (int x = 0; x < N; x++) {
    long targetX = offsetX + (x * stepsPerPointX);
    long stepsX = targetX - currentPosX; // всегда >= 0
    if (stepsX > 0) {
      moveStep(DIR_PIN_X, STEP_PIN_X, currentPosX, true, stepsX);
    }
    int lightValueA = analogRead(LIGHT_SENSOR_PIN);
    int lightValueB = analogRead(A1);
    int lightValueC = analogRead(A2);
    Serial.print(x);
    Serial.print(",");
    Serial.print(y);
    Serial.print(",");
    Serial.print(lightValueA);
    Serial.print(",");
    Serial.print(lightValueB);
    Serial.print(",");
    Serial.println(lightValueC);
  }

  y++;
  if (y >= N) {
    isScanning = false;
    y = 0;
    Serial.println("SCAN_END");
    Serial.println("System: SCAN finished.");
  }
}

// ====================================================================
// ОБРАБОТКА КОМАНД СЕРИАЛЬНОГО ПОРТА
// ====================================================================
void serialEvent() {
  static String inputString = "";
  while (Serial.available()) {
    char inChar = (char)Serial.read();
    inputString += inChar;
    if (inChar == '\n') {
      inputString.trim();
      processCommand(inputString);
      inputString = "";
    }
  }
}

void processCommand(String command) {
  command.trim();
  if (command.equalsIgnoreCase("START")) {
    if (currentMode == SCAN) {
      isScanning = true;
      Serial.println("System: SCAN command accepted.");
    } else {
      Serial.println("Error: START is only available in SCAN mode.");
    }
  }
  else if (command.equalsIgnoreCase("STOP")) {
    isScanning = false;
    isHoming = true;
    Serial.println("SCAN_END");
    Serial.println("System: STOP command received. Returning to Home.");
  }
  else if (command.length() >= 5 && 
      (command.startsWith("MODE,") || command.startsWith("mode,"))) {
    String modeStr = command.substring(5);
    modeStr.trim();
    modeStr.toUpperCase();
    if (modeStr == "SQUARE") {
      currentMode = SQUARE;
      isScanning = false;
      Serial.println(F("System: Mode switched to SQUARE. Drawing alignment box."));
    } else if (modeStr == "POINT") {
      currentMode = POINT;
      isScanning = false;
      Serial.println(F("System: Mode switched to POINT."));
    } else if (modeStr == "SCAN") {
      currentMode = SCAN;
      isScanning = false;
      Serial.println(F("System: Mode switched to SCAN. Use START to begin scan."));
    } else {
      Serial.println(F("Error: Unknown mode. Use MODE,SQUARE | MODE,POINT | MODE,SCAN"));
    }
  }
  else if (command.length() >= 10 && 
          (command.startsWith("DELAY,") || command.startsWith("delay,"))) {
    int commaIndex = command.indexOf(',');
    if (commaIndex != -1) {
      String usStr = command.substring(commaIndex + 1);
      usStr.trim();
      int us = usStr.toInt();
      if (us > 10) {
        microSecondsDelay = us;
        Serial.println("System: Delay set. microSecondsDelay = " + String(microSecondsDelay) + "us.");
      } else {
        Serial.println(F("Error: Delay value must be > 10 microseconds."));
      }
    } else {
      Serial.println(F("Error: Invalid DELAY format. Use DELAY,<us>"));
    }
  }
  else if (command.length() >= 10 && 
          (command.startsWith("DOWNSCALE,") || command.startsWith("downscale,"))) {
    int commaIndex = command.indexOf(',');
    if (commaIndex != -1) {
      String nStr = command.substring(commaIndex + 1);
      nStr.trim();
      int N = nStr.toInt();
      if (N >= 1 && range % N == 0) {
        DNSC = N;
        Serial.println("System: Downscale set to " + String(DNSC));
      } else {
        Serial.println("Error: Invalid downscale N. N must be >= 1 and a divisor of range (" + String(range) + ").");
      }
    } else {
      Serial.println(F("Error: Invalid DOWNSCALE format. Use DOWNSCALE,<N>"));
    }
  }
  else if (command.length() >= 7 && 
          (command.startsWith("RANGE,") || command.startsWith("range,"))) {
    int commaIndex = command.indexOf(',');
    if (commaIndex != -1) {
      String nStr = command.substring(commaIndex + 1);
      nStr.trim();
      int N = nStr.toInt();
      if (N > 0) {
        range = N;
        Serial.println("System: Scan range set to " + String(range) + ".");
      } else {
        Serial.println(F("Error: RANGE must be a positive integer."));
      }
    } else {
      Serial.println(F("Error: Invalid RANGE format. Use RANGE,<N>"));
    }
  }
  else if (command.length() >= 9 && 
          (command.startsWith("OFFSET,") || command.startsWith("offset,"))) {
    int firstComma = command.indexOf(',');
    int secondComma = command.indexOf(',', firstComma + 1);
    if (firstComma != -1 && secondComma != -1) {
      String xStr = command.substring(firstComma + 1, secondComma);
      String yStr = command.substring(secondComma + 1);
      xStr.trim();
      yStr.trim();
      if (xStr.length() > 0 && yStr.length() > 0) {
        offsetX = xStr.toInt();
        offsetY = yStr.toInt();
        Serial.println("System: Offset set. OffsetX=" + String(offsetX) + ", OffsetY=" + String(offsetY) + ".");
      } else {
        Serial.println(F("Error: X or Y value is empty in OFFSET command."));
      }
    } else {
      Serial.println(F("Error: Invalid OFFSET format. Use OFFSET,<X>,<Y>"));
    }
  }
  else if (command.length() >= 7 && (command.startsWith("MICROSTEP,") || command.startsWith("microstep,"))) {
    int commaIndex = command.indexOf(',');
    if (commaIndex != -1) {
      String nStr = command.substring(commaIndex + 1);
      nStr.trim();
      int N = nStr.toInt();
      if (N == 1 || N == 2 || N == 4 || N == 8 || N == 16 || N == 32 || N == 64 || N == 128 || N == 256) {
        driverX.microsteps(N);
        driverY.microsteps(N);
        currentMicrosteps = N; // ←←← КЛЮЧЕВОЕ ИЗМЕНЕНИЕ: обновляем текущий микрошаг
        Serial.println("System: Driver microsteps set to " + String(N) + ".");
      } else {
        Serial.println(F("Error: The number of microsteps can be one of the following: 1,2,4,8,16,32,64,128,256."));
      }
    } else {
      Serial.println("Error: Invalid MICROSTEP format. Use MICROSTEP,<N>");
    }
  }
  else {
    Serial.println("Error: Unknown command or invalid format: " + command);
  }
}
