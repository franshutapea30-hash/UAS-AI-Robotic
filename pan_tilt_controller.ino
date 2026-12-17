#include <Servo.h>

Servo servoPan;
Servo servoTilt;

const int PIN_PAN = 9;
const int PIN_TILT = 10;
const int PIN_LASER = 7;

void setup() {
  Serial.begin(115200);
  servoPan.attach(PIN_PAN);
  servoTilt.attach(PIN_TILT);
  pinMode(PIN_LASER, OUTPUT);

  servoPan.write(90);
  servoTilt.write(90);
  digitalWrite(PIN_LASER, LOW);
}

void loop() {
  if (Serial.available() > 0) {
    String data = Serial.readStringUntil('\n');
    int c1 = data.indexOf(',');
    int c2 = data.indexOf(',', c1 + 1);

    if (c1 > 0 && c2 > c1) {
      int pan = constrain(data.substring(0, c1).toInt(), 0, 180);
      int tilt = constrain(data.substring(c1 + 1, c2).toInt(), 0, 180);
      int laser = data.substring(c2 + 1).toInt();

      servoPan.write(pan);
      servoTilt.write(tilt);
      digitalWrite(PIN_LASER, laser == 1 ? HIGH : LOW);
    }
  }
}
