#!/usr/bin/env python3

import serial
import time
import sys

class ArduinoPWMController:
    def __init__(self, port='/dev/ttyUSB0', baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.connected = False
    
    def connect(self):
        try:
            print(f"Arduino接続中: {self.port}")
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(3)
            response = self.ser.readline().decode().strip()
            if response == "READY":
                self.connected = True
                print("✓ Arduino接続成功")
                return True
            else:
                print(f"✗ Arduino応答異常: '{response}'")
                return False
                
        except Exception as e:
            print(f"✗ Arduino接続失敗: {e}")
            return False
    
    def pwm_on(self):
        if not self.connected:
            print("✗ Arduino未接続")
            return False
        
        try:
            self.ser.write(b'1')
            response = self.ser.readline().decode().strip()
            success = response == "ON"
            if success:
                print("✓ PWM: ON (10Hz両チャンネル)")
            else:
                print(f"✗ PWM ON失敗: '{response}'")
            return success
        except Exception as e:
            print(f"✗ PWM ON エラー: {e}")
            return False
    
    def pwm_off(self):
        if not self.connected:
            print("✗ Arduino未接続")
            return False
        
        try:
            self.ser.write(b'0')
            response = self.ser.readline().decode().strip()
            success = response == "OFF"
            if success:
                print("✓ PWM: OFF")
            else:
                print(f"✗ PWM OFF失敗: '{response}'")
            return success
        except Exception as e:
            print(f"✗ PWM OFF エラー: {e}")
            return False
    
    def test_sequence(self):
        if not self.connected:
            print("✗ Arduino未接続")
            return
        
        print("\n=== PWM動作テスト開始 ===")
        
        tests = [
            ("PWM ON (3秒)", lambda: (self.pwm_on(), time.sleep(3))),
            ("PWM OFF (2秒)", lambda: (self.pwm_off(), time.sleep(2))),
            ("PWM ON (2秒)", lambda: (self.pwm_on(), time.sleep(2))),
            ("PWM OFF", lambda: self.pwm_off()),
        ]
        
        for test_name, test_func in tests:
            print(f"\n{test_name}...")
            test_func()
            time.sleep(0.5)
        
        print("\n✓ テストシーケンス完了")
    
    def interactive_control(self):
        if not self.connected:
            print("✗ Arduino未接続")
            return
        
        print("\n=== インタラクティブ制御モード ===")
        print("コマンド:")
        print("  1 または on  : PWM開始")
        print("  0 または off : PWM停止") 
        print("  t または test: テストシーケンス実行")
        print("  s または status: 接続状態確認")
        print("  q または quit: 終了")
        print()
        
        while True:
            try:
                cmd = input("PWM制御> ").strip().lower()
                
                if cmd in ['1', 'on']:
                    self.pwm_on()
                elif cmd in ['0', 'off']:
                    self.pwm_off()
                elif cmd in ['t', 'test']:
                    self.test_sequence()
                elif cmd in ['s', 'status']:
                    print(f"接続状態: {'✓ 接続中' if self.connected else '✗ 未接続'}")
                    print(f"ポート: {self.port}")
                elif cmd in ['q', 'quit', 'exit']:
                    break
                elif cmd == '':
                    continue
                else:
                    print("無効なコマンド。'q'で終了")
            
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"エラー: {e}")
    
    def disconnect(self):
        if self.ser and self.connected:
            print("\n終了処理中...")
            self.pwm_off()
            time.sleep(0.5)
            self.ser.close()
            self.connected = False
            print("✓ Arduino接続終了")

def find_arduino_ports():
    import glob
    
    patterns = [
        '/dev/ttyUSB*',
        '/dev/ttyACM*',
        '/dev/cu.usbserial*',
        '/dev/cu.usbmodem*',
    ]
    
    ports = []
    for pattern in patterns:
        ports.extend(glob.glob(pattern))
    
    return sorted(ports)

def main():
    print("=== Arduino PWM制御システム ===")
    
    if len(sys.argv) > 1:
        port = sys.argv[1]
    else:
        available_ports = find_arduino_ports()
        if available_ports:
            print("利用可能なポート:")
            for i, p in enumerate(available_ports):
                print(f"  {i+1}. {p}")
            
            try:
                choice = input(f"ポート選択 (1-{len(available_ports)}, Enterで{available_ports[0]}): ").strip()
                if choice == '':
                    port = available_ports[0]
                else:
                    port = available_ports[int(choice)-1]
            except (ValueError, IndexError):
                port = available_ports[0]
        else:
            port = '/dev/ttyUSB0'
            print(f"ポート自動検出失敗。デフォルト使用: {port}")
    
    print(f"使用ポート: {port}")
    
    controller = ArduinoPWMController(port)
    
    try:
        if controller.connect():
            controller.interactive_control()
        else:
            print("\nArduino接続に失敗しました。")
            print("確認事項:")
            print("- Arduinoが接続されているか")
            print("- receiver_v0.5.inoがアップロードされているか")
            print("- 正しいCOMポートが指定されているか")
            print("- 他のソフトがポートを使用していないか")
    
    except Exception as e:
        print(f"予期しないエラー: {e}")
    
    finally:
        controller.disconnect()

if __name__ == "__main__":
    main()