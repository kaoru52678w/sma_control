#!/usr/bin/env python3

import sys
import os
import cv2
import numpy as np
import serial
import time
import csv
from datetime import datetime

class MarkerArduinoSync:
    def __init__(self, camera_index=1, arduino_port='/dev/ttyUSB0', 
                 lower_hsv=(68, 90, 90), upper_hsv=(133, 255, 255),
                 min_area=100, max_area=10000, output_dir="output",
                 pwm_frequency=10.0, pwm_duty_cycle=0.01):
        self.camera_index = camera_index
        self.output_dir = output_dir
        self.pwm_frequency = pwm_frequency  # Hz
        self.pwm_duty_cycle = pwm_duty_cycle  # 0.0-1.0
        self.pwm_period = 1.0 / pwm_frequency  # seconds
        self.lower_hsv = np.array(lower_hsv)
        self.upper_hsv = np.array(upper_hsv)
        self.min_area = min_area
        self.max_area = max_area
        
        self.ser = None
        self.arduino_connected = False
        self.current_pwm_state = False
        
        self.pwm_start_time = None
        self.last_pwm_change_time = None
        self.pwm_cycle_count = 0
        
        self.video_writer = None
        self.recording = False
        self.start_time = None
        
        self.sync_log = []
        
        self.total_frames = 0
        self.detected_frames = 0
        self.pwm_on_frames = 0
        self.connect_arduino(arduino_port)
    
    def connect_arduino(self, port):
        try:
            self.ser = serial.Serial(port, 9600, timeout=1)
            self.arduino_connected = True
            print(f"シリアルポート接続: {port}")
            print("Arduino接続を待機中... receiver_v0.5を起動してください")
        except Exception as e:
            print(f"シリアルポート接続失敗: {e}")
            print("PWM制御なしで動画解析のみ実行します")
    
    def pwm_on(self):
        if not self.arduino_connected:
            return False
        
        try:
            self.ser.write(b'1')
            print("PWM: ON信号送信")
            return True
        except Exception as e:
            print(f"PWM ON失敗: {e}")
            return False
    
    def pwm_off(self):
        if not self.arduino_connected:
            return False
        
        try:
            self.ser.write(b'0')
            print("PWM: OFF信号送信")
            return True
        except Exception as e:
            print(f"PWM OFF失敗: {e}")
            return False
    
    def set_arduino_pwm(self, state):
        if not self.arduino_connected:
            return False
        
        if state != self.current_pwm_state:
            if state:
                success = self.pwm_on()
            else:
                success = self.pwm_off()
            
            if success:
                self.current_pwm_state = state
            return success
        
        return True
    
    def detect_marker(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_hsv, self.upper_hsv)
        
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        best_marker = None
        
        if contours:
            valid_contours = []
            for contour in contours:
                area = cv2.contourArea(contour)
                if self.min_area <= area <= self.max_area:
                    valid_contours.append((contour, area))
            
            if valid_contours:
                best_contour, best_area = max(valid_contours, key=lambda x: x[1])
                M = cv2.moments(best_contour)
                if M["m00"] != 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    best_marker = {
                        'center': (cx, cy),
                        'area': best_area,
                        'contour': best_contour
                    }
        
        return best_marker, mask
    
    def start_recording(self, width, height, fps):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_dir = f"{self.output_dir}/{timestamp}"
        os.makedirs(session_dir, exist_ok=True)
        
        video_filename = f"{session_dir}/iphone_sync_{timestamp}.mp4"
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.video_writer = cv2.VideoWriter(video_filename, fourcc, fps, (width, height))
        
        if self.video_writer.isOpened():
            self.recording = True
            self.start_time = time.time()
            self.current_session_dir = session_dir
            print(f"録画開始: {video_filename} (開始時刻: {self.start_time:.6f})")
        else:
            print("録画開始エラー")
    
    def stop_recording(self):
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
        self.recording = False
        print("録画停止")
    
    def start_live_recording(self):
        cap = cv2.VideoCapture(self.camera_index)
        
        if not cap.isOpened():
            print(f"エラー: カメラ{self.camera_index}に接続できません")
            return
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        cap.set(cv2.CAP_PROP_FPS, 30)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        print(f"iPhoneカメラ録画開始:")
        print(f"  カメラ: {self.camera_index}")
        print(f"  解像度: {width}x{height}")
        print(f"  FPS: {fps}")
        print(f"  Arduino: {'接続済み' if self.arduino_connected else '未接続'}")
        print(f"  HSV範囲: {self.lower_hsv} - {self.upper_hsv}")
        print(f"  操作: '1'でPWM ON, '0'でPWM OFF, 'r'で録画開始/停止, 'q'で終了")
        print()
        os.makedirs(self.output_dir, exist_ok=True)
        
        frame_count = 0
        manual_pwm_on = False
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("フレーム読み取りエラー")
                break
            
            frame_count += 1
            timestamp = time.time()
            
            marker, mask = self.detect_marker(frame)
            detected = marker is not None
            
            current_pwm = manual_pwm_on and self.arduino_connected
            if self.recording and self.video_writer:
                self.video_writer.write(frame)
            
            if detected:
                self.detected_frames += 1
            if current_pwm:
                self.pwm_on_frames += 1
                
            self.total_frames = frame_count
            
            if self.recording or manual_pwm_on:
                video_relative_time = timestamp - self.start_time if self.recording and self.start_time else None
                
                log_entry = {
                    'frame': frame_count,
                    'timestamp': timestamp,
                    'recording': self.recording,
                    'manual_pwm_on': manual_pwm_on,
                    'video_start_time': self.start_time,
                    'video_relative_time': video_relative_time,
                    'detected': detected,
                    'pwm_actual': current_pwm
                }
            
                if marker:
                    log_entry.update({
                        'marker_x': marker['center'][0],
                        'marker_y': marker['center'][1], 
                        'marker_area': marker['area']
                    })
                
                self.sync_log.append(log_entry)
            
            # 可視化
            display_frame = self.create_live_display_frame(frame, marker, mask, 
                                                         detected, current_pwm, frame_count, 
                                                         self.recording, manual_pwm_on)
            
            cv2.imshow("iPhone Live Recording + Arduino Sync", display_frame)
            
            # キー入力処理
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("終了")
                break
            elif key == ord('r'):
                if not self.recording:
                    self.start_recording(width, height, fps)
                else:
                    self.stop_recording()
            elif key == ord('1'):
                if self.arduino_connected:
                    if self.pwm_on():
                        manual_pwm_on = True
                        print("PWM: ON")
                else:
                    print("Arduino未接続")
            elif key == ord('0'):
                if self.arduino_connected:
                    if self.pwm_off():
                        manual_pwm_on = False
                        print("PWM: OFF")
                else:
                    print("Arduino未接続")
        
        if self.recording:
            self.stop_recording()
            
        if self.arduino_connected:
            self.pwm_off()
            self.ser.close()
        
        cap.release()
        cv2.destroyAllWindows()
        
        if self.sync_log:
            self.save_results()
            self.show_statistics()
    
    def create_live_display_frame(self, frame, marker, mask, detected, pwm_on, frame_count, recording, manual_pwm_on):
        if marker:
            center = marker['center']
            cv2.circle(frame, center, 12, (0, 255, 0), -1)
            cv2.circle(frame, center, 18, (255, 255, 255), 2)
            cv2.drawContours(frame, [marker['contour']], -1, (0, 255, 255), 2)
        
        status_color = (0, 255, 0) if detected else (0, 0, 255)
        pwm_color = (0, 255, 0) if pwm_on else (0, 0, 255)
        
        cv2.putText(frame, f"Marker: {'DETECTED' if detected else 'NOT FOUND'}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        cv2.putText(frame, f"PWM: {'ON' if pwm_on else 'OFF'}", 
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, pwm_color, 2)
        
        cv2.putText(frame, f"Frame: {frame_count}", 
                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        rec_color = (0, 0, 255) if recording else (100, 100, 100)
        cv2.putText(frame, f"REC: {'ON' if recording else 'OFF'}", 
                   (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, rec_color, 2)
        
        ard_color = (0, 255, 0) if manual_pwm_on else (100, 100, 100)
        cv2.putText(frame, f"Manual PWM: {'ON' if manual_pwm_on else 'OFF'}", 
                   (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.5, ard_color, 1)
        
        arduino_status = "Connected" if self.arduino_connected else "Disconnected"
        arduino_color = (0, 255, 0) if self.arduino_connected else (0, 0, 255)
        cv2.putText(frame, f"Arduino: {arduino_status}", 
                   (10, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, arduino_color, 1)
        
        if marker:
            cv2.putText(frame, f"Area: {marker['area']:.0f}", 
                       (10, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def save_results(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        save_dir = getattr(self, 'current_session_dir', self.output_dir)
        csv_file = f"{save_dir}/sync_log_{timestamp}.csv"
        
        fieldnames = [
            'frame', 'timestamp', 'recording', 'manual_pwm_on', 'video_start_time',
            'video_relative_time', 'detected', 'pwm_actual',
            'marker_x', 'marker_y', 'marker_area'
        ]
        
        with open(csv_file, 'w', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.sync_log)
        
        print(f"\n✓ 同期ログ保存: {csv_file}")
        
        stats_file = f"{save_dir}/sync_stats_{timestamp}.txt"
        with open(stats_file, 'w') as f:
            f.write("=== iPhoneライブ録画-Arduino同期統計 ===\n")
            f.write(f"カメラ: {self.camera_index}\n")
            f.write(f"処理日時: {datetime.now()}\n")
            f.write(f"HSV範囲: {self.lower_hsv} - {self.upper_hsv}\n")
            f.write(f"面積範囲: {self.min_area} - {self.max_area}\n\n")
            f.write(f"総フレーム数: {self.total_frames}\n")
            f.write(f"マーカー検出: {self.detected_frames} ({self.detected_frames/self.total_frames*100:.1f}%)\n")
            f.write(f"PWM ON時間: {self.pwm_on_frames} ({self.pwm_on_frames/self.total_frames*100:.1f}%)\n")
            
            pwm_frames = sum(1 for log in self.sync_log if log['pwm_actual'])
            f.write(f"PWM使用: {pwm_frames}/{self.total_frames} ({pwm_frames/self.total_frames*100:.1f}%)\n")
        
        print(f"✓ 統計ファイル保存: {stats_file}")
    
    def show_statistics(self):
        print(f"\n=== 同期解析結果 ===")
        print(f"総フレーム数: {self.total_frames}")
        print(f"マーカー検出率: {self.detected_frames/self.total_frames*100:.1f}% ({self.detected_frames}フレーム)")
        print(f"PWM ON率: {self.pwm_on_frames/self.total_frames*100:.1f}% ({self.pwm_on_frames}フレーム)")
        
        if self.arduino_connected:
            pwm_frames = sum(1 for log in self.sync_log if log['pwm_actual'])
            print(f"PWM使用率: {pwm_frames/self.total_frames*100:.1f}%")

def main():
    print("使用法: python3 marker_arduino_sync.py [COMポート] [カメラインデックス] [PWM周波数] [デューティ比]")
    print("例: python3 marker_arduino_sync.py /dev/ttyUSB0 1 10.0 0.01")
    print()
    
    arduino_port = sys.argv[1] if len(sys.argv) > 1 else '/dev/ttyUSB0'
    camera_index = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    pwm_frequency = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
    pwm_duty_cycle = float(sys.argv[4]) if len(sys.argv) > 4 else 0.01
    
    lower_hsv = (68, 90, 90)
    upper_hsv = (133, 255, 255)
    
    print(f"設定: PWM周波数={pwm_frequency}Hz, デューティ比={pwm_duty_cycle*100:.1f}%")
    print()
    
    sync_analyzer = MarkerArduinoSync(
        camera_index=camera_index,
        arduino_port=arduino_port,
        lower_hsv=lower_hsv,
        upper_hsv=upper_hsv,
        pwm_frequency=pwm_frequency,
        pwm_duty_cycle=pwm_duty_cycle
    )
    
    try:
        sync_analyzer.start_live_recording()
    except KeyboardInterrupt:
        print("\n処理が中断されました")

if __name__ == "__main__":
    main()
