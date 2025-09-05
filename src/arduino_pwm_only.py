#!/usr/bin/env python3

import sys
import serial
import time
import csv
import os
from datetime import datetime
import threading
import select
import sys

class ArduinoPWMControl:
    def __init__(self, arduino_port='/dev/ttyUSB0', pwm_frequency=10.0, pwm_duty_cycle=0.01, output_dir="output"):
        self.arduino_port = arduino_port
        self.pwm_frequency = pwm_frequency
        self.pwm_duty_cycle = pwm_duty_cycle
        self.pwm_period = 1.0 / pwm_frequency
        self.output_dir = output_dir
        
        # Arduino接続
        self.ser = None
        self.arduino_connected = False
        self.current_pwm_state = False
        
        # PWM制御
        self.pwm_start_time = None
        self.last_pwm_change_time = None
        self.pwm_cycle_count = 0
        
        # ログデータ
        self.pwm_log = []
        
        # Arduino接続試行
        self.connect_arduino(arduino_port)
        
        # 出力ディレクトリ作成
        os.makedirs(output_dir, exist_ok=True)
    
    def connect_arduino(self, port):
        try:
            print(f"Arduino接続中: {port}")
            self.ser = serial.Serial(port, 9600, timeout=0.1)
            time.sleep(3)
            
            response = self.ser.readline().decode().strip()
            if response == "READY":
                self.arduino_connected = True
                print("✓ Arduino接続成功")
            else:
                print(f"Arduino応答異常: '{response}'")
        except Exception as e:
            print(f"Arduino接続失敗: {e}")
    
    def set_arduino_pwm(self, state):
        if not self.arduino_connected:
            return False
        
        try:
            if state != self.current_pwm_state:
                cmd = b'1' if state else b'0'
                self.ser.write(cmd)
                
                response = self.ser.readline().decode().strip()
                expected = "ON" if state else "OFF"
                
                if response == expected:
                    self.current_pwm_state = state
                    return True
                else:
                    print(f"Arduino応答エラー: 期待'{expected}', 実際'{response}'")
                    return False
            
            return True
                    
        except Exception as e:
            print(f"Arduino制御エラー: {e}")
            return False
    
    def start_pwm_control(self):
        print("=== Arduino PWM制御 ===")
        print(f"Arduino: {'接続済み' if self.arduino_connected else '未接続'}")
        print(f"PWM設定: {self.pwm_frequency}Hz, デューティ比{self.pwm_duty_cycle*100:.1f}%")
        print(f"操作: 'a' + Enter でPWM開始/停止, 'q' + Enter で終了")
        print()
        
        if not self.arduino_connected:
            print("Arduino未接続のため制御できません")
            return
        
        pwm_active = False
        
        print("コマンド入力待機中...")
        
        def pwm_loop():
            while pwm_active:
                current_time = time.time()
                
                elapsed_time = current_time - self.pwm_start_time
                cycle_position = (elapsed_time % self.pwm_period) / self.pwm_period
                pwm_should_be_on = cycle_position < self.pwm_duty_cycle
                
                if pwm_should_be_on != self.current_pwm_state:
                    pwm_success = self.set_arduino_pwm(pwm_should_be_on)
                    if pwm_success:
                        self.last_pwm_change_time = current_time
                        if pwm_should_be_on:
                            self.pwm_cycle_count += 1
                    
                    log_entry = {
                        'timestamp': current_time,
                        'pwm_relative_time': elapsed_time,
                        'pwm_cycle_count': self.pwm_cycle_count,
                        'pwm_frequency': self.pwm_frequency,
                        'pwm_duty_cycle': self.pwm_duty_cycle,
                        'pwm_cycle_phase': cycle_position,
                        'pwm_should_be_on': pwm_should_be_on,
                        'pwm_actual': self.current_pwm_state,
                        'arduino_success': pwm_success,
                        'serial_command_time': self.last_pwm_change_time
                    }
                    self.pwm_log.append(log_entry)
                
                time.sleep(0.001)
        
        pwm_thread = None
        
        try:
            while True:
                command = input("コマンド (a: PWM切替, q: 終了): ").strip().lower()
                
                if command == 'q':
                    print("終了")
                    break
                elif command == 'a':
                    if not pwm_active:
                        pwm_active = True
                        self.pwm_start_time = time.time()
                        self.pwm_cycle_count = 0
                        pwm_thread = threading.Thread(target=pwm_loop, daemon=True)
                        pwm_thread.start()
                        print(f"PWM制御開始 ({self.pwm_frequency}Hz, {self.pwm_duty_cycle*100:.1f}%)")
                    else:
                        pwm_active = False
                        if pwm_thread:
                            pwm_thread.join(timeout=1)
                        self.set_arduino_pwm(False)
                        print("PWM制御停止")
                else:
                    print("無効なコマンドです。'a'または'q'を入力してください。")
                
        except KeyboardInterrupt:
            print("\n制御が中断されました")
        finally:
            if pwm_active:
                self.set_arduino_pwm(False)
            if self.arduino_connected:
                self.ser.close()
            
            if self.pwm_log:
                self.save_pwm_log()
    
    def save_pwm_log(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_dir = f"{self.output_dir}/{timestamp}"
        os.makedirs(session_dir, exist_ok=True)
        
        csv_file = f"{session_dir}/pwm_only_log_{timestamp}.csv"
        
        fieldnames = [
            'timestamp', 'pwm_relative_time', 'pwm_cycle_count', 'pwm_frequency',
            'pwm_duty_cycle', 'pwm_cycle_phase', 'pwm_should_be_on', 'pwm_actual',
            'arduino_success', 'serial_command_time'
        ]
        
        with open(csv_file, 'w', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.pwm_log)
        
        print(f"✓ PWMログ保存: {csv_file}")
        
        stats_file = f"{session_dir}/pwm_only_stats_{timestamp}.txt"
        with open(stats_file, 'w') as f:
            f.write("=== Arduino PWM制御統計 ===\n")
            f.write(f"処理日時: {datetime.now()}\n")
            f.write(f"PWM周波数: {self.pwm_frequency}Hz\n")
            f.write(f"PWMデューティ比: {self.pwm_duty_cycle*100:.1f}%\n")
            f.write(f"総ログ数: {len(self.pwm_log)}\n")
            
            if self.pwm_log:
                total_time = self.pwm_log[-1]['pwm_relative_time']
                total_cycles = max(log['pwm_cycle_count'] for log in self.pwm_log)
                actual_frequency = total_cycles / total_time if total_time > 0 else 0
                f.write(f"実行時間: {total_time:.2f}秒\n")
                f.write(f"実行サイクル数: {total_cycles}\n")
                f.write(f"実測周波数: {actual_frequency:.3f}Hz\n")
        
        print(f"✓ PWM統計保存: {stats_file}")

def main():
    print("使用法: python3 arduino_pwm_only.py [COMポート] [PWM周波数] [デューティ比]")
    print("例: python3 arduino_pwm_only.py /dev/ttyUSB0 10.0 0.01")
    print()
    
    arduino_port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyUSB0'
    pwm_frequency = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
    pwm_duty_cycle = float(sys.argv[3]) if len(sys.argv) > 3 else 0.01
    
    print(f"設定: PWM周波数={pwm_frequency}Hz, デューティ比={pwm_duty_cycle*100:.1f}%")
    print()
    
    pwm_controller = ArduinoPWMControl(
        arduino_port=arduino_port,
        pwm_frequency=pwm_frequency,
        pwm_duty_cycle=pwm_duty_cycle
    )
    
    try:
        pwm_controller.start_pwm_control()
    except KeyboardInterrupt:
        print("\n処理が中断されました")

if __name__ == "__main__":
    main()