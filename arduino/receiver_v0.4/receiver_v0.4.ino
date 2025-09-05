// Arduino Pro Mini 3.3V/8MHz版 TB6612FNG制御 モノポーラー10Hz PWM
// 単極性（常に同じ方向）、10Hz、変調なしのシンプルなPWM出力

// ======= チャネル選択設定 =======
#define USE_CHANNEL_A true  // Aチャネルを使用する場合true
#define USE_CHANNEL_B true   // Bチャネルを使用する場合true

// ======= ピン設定 =======
const int PWMA_PIN = 9;    // Timer1 OC1A
const int PWMB_PIN = 10;   // Timer1 OC1B
const int AIN1_PIN = 2;    // A側方向制御1
const int AIN2_PIN = 4;    // A側方向制御2
const int BIN1_PIN = 3;    // B側方向制御1
const int BIN2_PIN = 5;    // B側方向制御2
const int STBY_PIN = 6;    // スタンバイピン

// ======= PWM設定 =======
const unsigned long PWM_FREQUENCY = 1;     // PWM周波数: 10Hz
const float DUTY_CYCLE = 0.01;               // デューティ比: 50%

// ======= システム状態管理 =======
boolean pwmEnabled = false;

void setup() {
  Serial.begin(9600);
  
  // ピンモード設定
  pinMode(PWMA_PIN, OUTPUT);
  pinMode(PWMB_PIN, OUTPUT);
  pinMode(AIN1_PIN, OUTPUT);
  pinMode(AIN2_PIN, OUTPUT);
  pinMode(BIN1_PIN, OUTPUT);
  pinMode(BIN2_PIN, OUTPUT);
  pinMode(STBY_PIN, OUTPUT);
  
  // 初期状態設定（全てOFF）
  digitalWrite(AIN1_PIN, LOW);
  digitalWrite(AIN2_PIN, LOW);
  digitalWrite(BIN1_PIN, LOW);
  digitalWrite(BIN2_PIN, LOW);
  digitalWrite(PWMA_PIN, LOW);
  digitalWrite(PWMB_PIN, LOW);
  digitalWrite(STBY_PIN, LOW);
  
  // 起動メッセージ
  Serial.println("モノポーラー10Hz PWM制御システム - 起動");
  Serial.print("PWM周波数: ");
  Serial.print(PWM_FREQUENCY);
  Serial.println("Hz");
  Serial.print("デューティ比: ");
  Serial.print(DUTY_CYCLE * 100);
  Serial.println("%");
  Serial.println("極性: 単極性（固定方向）");
  
  // 自動でPWM出力を開始
  enablePWM();
  Serial.println("モノポーラーPWM: 開始");
}

void loop() {
  // メインループは空（すべてハードウェアPWMで制御）
  
  // 1秒ごとに状態を表示
  static unsigned long lastStatusTime = 0;
  if (millis() - lastStatusTime > 1000) {
    lastStatusTime = millis();
    Serial.println("PWM出力中 - 10Hz モノポーラー");
  }
  
  delay(100);
}

// モータードライバの方向制御設定（モノポーラー = 単一方向）
void setChannelDirection() {
  // A側制御（正方向に固定）
  if (USE_CHANNEL_A) {
    digitalWrite(AIN1_PIN, HIGH);  // 正方向
    digitalWrite(AIN2_PIN, LOW);
  }
  
  // B側制御（正方向に固定）
  if (USE_CHANNEL_B) {
    digitalWrite(BIN1_PIN, HIGH);  // 正方向
    digitalWrite(BIN2_PIN, LOW);
  }
}

// PWMレジスタ更新
void updatePWMRegisters() {
  uint16_t ocrValue = (uint16_t)(ICR1 * DUTY_CYCLE);
  
  // PWMデューティ比設定
  if (USE_CHANNEL_A) {
    OCR1A = ocrValue;
  }
  if (USE_CHANNEL_B) {
    OCR1B = ocrValue;
  }
}

// PWM有効化
void enablePWM() {
  // TB6612FNGスタンバイ解除
  digitalWrite(STBY_PIN, HIGH);
  
  // モータードライバの方向設定（モノポーラー）
  setChannelDirection();
  
  // Timer1でPWM生成
  setupTimer1PWM();
  
  // PWMデューティ比設定
  updatePWMRegisters();
  
  pwmEnabled = true;
}

// PWM無効化
void disablePWM() {
  // TB6612FNGスタンバイ
  digitalWrite(STBY_PIN, LOW);
  
  // タイマー停止
  TCCR1B &= ~((1 << CS12) | (1 << CS11) | (1 << CS10));
  
  // 全ピンLOW
  digitalWrite(PWMA_PIN, LOW);
  digitalWrite(PWMB_PIN, LOW);
  digitalWrite(AIN1_PIN, LOW);
  digitalWrite(AIN2_PIN, LOW);
  digitalWrite(BIN1_PIN, LOW);
  digitalWrite(BIN2_PIN, LOW);
  
  pwmEnabled = false;
}

// Timer1設定（10Hz PWM生成用）
void setupTimer1PWM() {
  // レジスタリセット
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1 = 0;
  
  // 高速PWMモード（TOP=ICR1）
  TCCR1A |= (1 << WGM11);
  TCCR1B |= (1 << WGM13) | (1 << WGM12);
  
  // プリスケーラ設定
  // 10Hzの場合、TOP値が大きくなるので1024分周を使用
  TCCR1B |= (1 << CS12) | (1 << CS10);  // 1024分周
  
  // TOP値計算（8MHz / 1024 / 10Hz = 781.25 ≈ 781）
  uint16_t top = (8000000UL / 1024 / PWM_FREQUENCY) - 1;
  ICR1 = top;
  
  // PWM出力有効化（非反転モード）
  if (USE_CHANNEL_A) {
    TCCR1A |= (1 << COM1A1);  // OC1A(Pin 9)でPWM出力
  }
  if (USE_CHANNEL_B) {
    TCCR1A |= (1 << COM1B1);  // OC1B(Pin 10)でPWM出力
  }
  
  Serial.print("TOP値: ");
  Serial.println(top);
}