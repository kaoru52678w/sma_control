#!/usr/bin/env python3

import sys
import os
import cv2
import numpy as np
import serial
import time
from datetime import datetime

class MarkerArduinoTracker:
    def __init__(self, input_video, arduino_port='/dev/ttyUSB0', 
                 lower_hsv=(15, 100, 100), upper_hsv=(35, 255, 255)):
        self.input_video = input_video
        self.lower_hsv = np.array(lower_hsv)
        self.upper_hsv = np.array(upper_hsv)
        
        self.ser = None
        self.arduino_connected = False
        self.connect_arduino(arduino_port)
        
        self.tracking_log = []
        self.marker_detected = False
        
    def connect_arduino(self, port):
        try:
            self.ser = serial.Serial(port, 9600, timeout=0.1)
            time.sleep(2)
            response = self.ser.readline().decode().strip()
            if response == "READY":
                self.arduino_connected = True
                print(f"Arduino接続: {port}")
            else:
                print("Arduino応答なし")
        except Exception as e:
            print(f"Arduino接続失敗: {e}")
    
    def arduino_pwm(self, state):
        if not self.arduino_connected:
            return
        
        try:
            cmd = b'1' if state else b'0'
            self.ser.write(cmd)
        except Exception as e:
            print(f"Arduino制御エラー: {e}")
    
    def find_marker(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_hsv, self.upper_hsv)
        
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(largest_contour)
            
            if area > 100:
                M = cv2.moments(largest_contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    return (cx, cy), area
        
        return None, 0
    
    def process_video(self):
        cap = cv2.VideoCapture(self.input_video)
        
        frame_count = 0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print("追跡開始...")
        print("ESCキーで中断")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            timestamp = time.time()
            
            center, area = self.find_marker(frame)
            detected = center is not None
            
            if detected != self.marker_detected:
                self.arduino_pwm(detected)
                self.marker_detected = detected
            
            log_entry = {
                'frame': frame_count,
                'timestamp': timestamp,
                'detected': detected,
                'arduino_pwm': detected
            }
            
            if detected:
                log_entry['x'] = center[0]
                log_entry['y'] = center[1]
                log_entry['area'] = area
            
            self.tracking_log.append(log_entry)
            
            if detected:
                cv2.circle(frame, center, 10, (0, 255, 0), -1)
                cv2.putText(frame, f"DETECTED - PWM ON", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            else:
                cv2.putText(frame, f"NO MARKER - PWM OFF", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            cv2.putText(frame, f"Frame: {frame_count}/{total_frames}", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            cv2.imshow("Marker + Arduino Control", frame)
            
            if cv2.waitKey(1) & 0xFF == 27:
                break
        
        self.arduino_pwm(False)
        cap.release()
        cv2.destroyAllWindows()
        
        self.save_log()
        
        if self.ser:
            self.ser.close()
    
    def save_log(self):
        import csv
        
        base_name = os.path.splitext(os.path.basename(self.input_video))[0]
        log_file = f"output/{base_name}_arduino_log.csv"
        
        os.makedirs("output", exist_ok=True)
        
        with open(log_file, 'w', newline='') as csvfile:
            fieldnames = ['frame', 'timestamp', 'detected', 'arduino_pwm', 'x', 'y', 'area']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for entry in self.tracking_log:
                writer.writerow(entry)
        
        print(f"ログ保存: {log_file}")
        
        detected_frames = sum(1 for entry in self.tracking_log if entry['detected'])
        total_frames = len(self.tracking_log)
        detection_rate = detected_frames / total_frames * 100 if total_frames > 0 else 0
        
        print(f"検出率: {detection_rate:.1f}% ({detected_frames}/{total_frames})")

def main():
    if len(sys.argv) < 2:
        print("使用法: python3 track_with_arduino.py <動画ファイル> [COMポート]")
        return
    
    input_video = sys.argv[1]
    arduino_port = sys.argv[2] if len(sys.argv) > 2 else '/dev/ttyUSB0'
    
    if not os.path.exists(input_video):
        print(f"動画ファイルが見つかりません: {input_video}")
        return
    
    tracker = MarkerArduinoTracker(input_video, arduino_port)
    tracker.process_video()

if __name__ == "__main__":
    main()