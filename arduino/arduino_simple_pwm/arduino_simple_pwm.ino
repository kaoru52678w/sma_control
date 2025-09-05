// Arduino PWM制御 - シンプル版
// シリアルコマンド: "1" = PWM ON, "0" = PWM OFF

const int PWM_PIN = 9;    // PWM出力ピン
const int DIR1_PIN = 2;   // 方向制御1
const int DIR2_PIN = 4;   // 方向制御2 
const int STBY_PIN = 6;   // スタンバイピン

boolean pwmActive = false;

void setup() {
  Serial.begin(9600);
  
  pinMode(PWM_PIN, OUTPUT);
  pinMode(DIR1_PIN, OUTPUT);
  pinMode(DIR2_PIN, OUTPUT);
  pinMode(STBY_PIN, OUTPUT);
  
  // 初期状態: 全てOFF
  digitalWrite(PWM_PIN, LOW);
  digitalWrite(DIR1_PIN, LOW);
  digitalWrite(DIR2_PIN, LOW);
  digitalWrite(STBY_PIN, LOW);
  
  Serial.println("READY");
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();
    
    if (cmd == '1') {
      startPWM();
      Serial.println("ON");
    }
    else if (cmd == '0') {
      stopPWM();
      Serial.println("OFF");
    }
  }
}

void startPWM() {
  digitalWrite(STBY_PIN, HIGH);  // スタンバイ解除
  digitalWrite(DIR1_PIN, HIGH);  // 方向設定
  digitalWrite(DIR2_PIN, LOW);
  
  // 10Hz PWM開始
  analogWrite(PWM_PIN, 128);  // 50%デューティ比
  pwmActive = true;
}

void stopPWM() {
  digitalWrite(STBY_PIN, LOW);   // スタンバイ
  digitalWrite(PWM_PIN, LOW);
  digitalWrite(DIR1_PIN, LOW);
  digitalWrite(DIR2_PIN, LOW);
  pwmActive = false;
}