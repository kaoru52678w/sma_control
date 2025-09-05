#!/usr/bin/env python3

import serial
import time

import sys

class ArduinoController:
    def __init__(self, port='/dev/ttyUSB0', baudrate=9600):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.connected = False
    
    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            self.connected = True
            print(f"シリアルポート接続: {self.port}")
            print("Arduino接続を待機中... receiver_v0.5を起動してください")
            return True
                
        except Exception as e:
            print(f"シリアルポート接続失敗: {e}")
            return False
    
    def pwm_on(self):
        if not self.connected:
            return False
        
        try:
            self.ser.write(b'1')
            print("PWM: ON信号送信")
            return True
        except Exception as e:
            print(f"PWM ON失敗: {e}")
            return False
    
    def pwm_off(self):
        if not self.connected:
            return False
        
        try:
            self.ser.write(b'0')
            print("PWM: OFF信号送信")
            return True
        except Exception as e:
            print(f"PWM OFF失敗: {e}")
            return False
    
    def disconnect(self):
        if self.ser:
            self.pwm_off()
            self.ser.close()
            self.connected = False
            print("Arduino接続終了")

def main():
    port = sys.argv[1] if len(sys.argv) > 1 else '/dev/tty.usbserial-D30DKQNH'
    
    arduino = ArduinoController(port)
    
    if not arduino.connect():
        print("Arduino接続失敗")
        return
    
    try:
        print("コマンド:")
        print("  1: PWM ON")
        print("  0: PWM OFF") 
        print("  q: 終了")
        
        while True:
            cmd = input("> ").strip()
            
            if cmd == '1':
                arduino.pwm_on()
            elif cmd == '0':
                arduino.pwm_off()
            elif cmd == 'q':
                break
            else:
                print("無効なコマンド")
    
    except KeyboardInterrupt:
        pass
    finally:
        arduino.disconnect()

if __name__ == "__main__":
    main()