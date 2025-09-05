#!/usr/bin/env python3

import cv2
import pandas as pd
import numpy as np
import os
import sys
from datetime import datetime
from collections import deque

class VisualizationCreator:
    def __init__(self, video_path, csv_path, output_path=None):
        self.video_path = video_path
        self.csv_path = csv_path
        self.output_path = output_path
        
        self.df = pd.read_csv(csv_path)
        
        self.trajectory_length = 100
        self.trajectory_points = deque(maxlen=self.trajectory_length)
        
        self.trajectory_color = (0, 255, 255)
        self.pwm_on_color = (0, 0, 255)
        self.pwm_off_color = (0, 255, 0)
        self.marker_color = (255, 0, 255)
        
        print(f"Loaded CSV with {len(self.df)} entries")
        print(f"Video: {video_path}")
        print(f"CSV: {csv_path}")
    
    def create_visualization(self):
        
        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            print(f"Error: Cannot open video {self.video_path}")
            return False
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print(f"Video properties: {width}x{height}, {fps}fps, {total_frames} frames")
        
        if self.output_path is None:
            base_name = os.path.splitext(os.path.basename(self.video_path))[0]
            output_dir = os.path.dirname(self.video_path)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.output_path = f"{output_dir}/visualized_{base_name}_{timestamp}.mp4"
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.output_path, fourcc, fps, (width, height))
        
        if not out.isOpened():
            print("Error: Cannot create output video")
            cap.release()
            return False
        
        print(f"Creating visualization: {self.output_path}")
        
        frame_idx = 0
        processed_frames = 0
        
        video_start_time = self.df['video_start_time'].iloc[0] if not self.df.empty else None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_idx += 1
            
            csv_entry = self.find_csv_entry(frame_idx, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0, video_start_time)
            
            enhanced_frame = self.enhance_frame(frame, csv_entry, frame_idx)
            
            out.write(enhanced_frame)
            processed_frames += 1
            
            if processed_frames % 100 == 0:
                progress = (processed_frames / total_frames) * 100
                print(f"Progress: {processed_frames}/{total_frames} frames ({progress:.1f}%)")
        
        cap.release()
        out.release()
        
        print(f"✓ Visualization created: {self.output_path}")
        print(f"Processed {processed_frames} frames")
        
        return True
    
    def find_csv_entry(self, frame_idx, video_time, video_start_time):
        if self.df.empty:
            return None
        
        frame_matches = self.df[self.df['frame'] == frame_idx]
        if not frame_matches.empty:
            return frame_matches.iloc[0]
        
        if video_start_time is not None:
            current_relative_time = video_time
            time_matches = self.df[
                abs(self.df['video_relative_time'] - current_relative_time) < 0.1
            ]
            if not time_matches.empty:
                return time_matches.iloc[0]
        
        closest_idx = (self.df['frame'] - frame_idx).abs().idxmin()
        return self.df.loc[closest_idx]
    
    def enhance_frame(self, frame, csv_entry, frame_idx):
        enhanced = frame.copy()
        
        if csv_entry is not None:
            if pd.notna(csv_entry.get('marker_x')) and pd.notna(csv_entry.get('marker_y')):
                marker_pos = (int(csv_entry['marker_x']), int(csv_entry['marker_y']))
                
                self.trajectory_points.append(marker_pos)
                
                cv2.circle(enhanced, marker_pos, 8, self.marker_color, -1)
                cv2.circle(enhanced, marker_pos, 12, (255, 255, 255), 2)
                
                if pd.notna(csv_entry.get('marker_area')):
                    area_text = f"Area: {csv_entry['marker_area']:.0f}"
                    cv2.putText(enhanced, area_text, 
                              (marker_pos[0] + 15, marker_pos[1] - 15),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        if len(self.trajectory_points) > 1:
            points = list(self.trajectory_points)
            for i in range(len(points) - 1):
                alpha = (i + 1) / len(points)
                color = tuple(int(c * alpha) for c in self.trajectory_color)
                thickness = max(1, int(3 * alpha))
                cv2.line(enhanced, points[i], points[i + 1], color, thickness)
        
        enhanced = self.add_info_overlay(enhanced, csv_entry, frame_idx)
        
        return enhanced
    
    def add_info_overlay(self, frame, csv_entry, frame_idx):
        overlay = frame.copy()
        
        cv2.rectangle(overlay, (10, 10), (400, 160), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        y_pos = 35
        line_height = 25
        
        cv2.putText(frame, f"Frame: {frame_idx}", 
                   (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        y_pos += line_height
        
        if csv_entry is not None:
            detected = csv_entry.get('detected', False)
            detection_color = (0, 255, 0) if detected else (0, 0, 255)
            cv2.putText(frame, f"Marker: {'DETECTED' if detected else 'NOT FOUND'}", 
                       (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.6, detection_color, 2)
            y_pos += line_height
            
            pwm_actual = csv_entry.get('pwm_actual', False)
            manual_pwm = csv_entry.get('manual_pwm_on', False)
            
            pwm_color = self.pwm_on_color if pwm_actual else self.pwm_off_color
            cv2.putText(frame, f"PWM: {'ON' if pwm_actual else 'OFF'}", 
                       (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.6, pwm_color, 2)
            y_pos += line_height
            
            manual_color = (0, 255, 255) if manual_pwm else (100, 100, 100)
            cv2.putText(frame, f"Manual: {'ACTIVE' if manual_pwm else 'INACTIVE'}", 
                       (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.5, manual_color, 1)
            y_pos += line_height
            
            recording = csv_entry.get('recording', False)
            rec_color = (0, 0, 255) if recording else (100, 100, 100)
            cv2.putText(frame, f"Recording: {'ON' if recording else 'OFF'}", 
                       (20, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.5, rec_color, 1)
        
        if csv_entry is not None and csv_entry.get('pwm_actual', False):
            cv2.circle(frame, (frame.shape[1] - 50, 50), 25, self.pwm_on_color, -1)
            cv2.putText(frame, "PWM", (frame.shape[1] - 75, 55), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            cv2.circle(frame, (frame.shape[1] - 50, 50), 25, (100, 100, 100), 2)
        
        return frame

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 visualization_creator.py <video_path> <csv_path> [output_path]")
        print("Example: python3 visualization_creator.py output/20250903_223541/iphone_sync_20250903_223541.mp4 output/20250903_223541/sync_log_20250903_223651.csv")
        return
    
    video_path = sys.argv[1]
    csv_path = sys.argv[2]
    output_path = sys.argv[3] if len(sys.argv) > 3 else None
    
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        return
    
    if not os.path.exists(csv_path):
        print(f"Error: CSV file not found: {csv_path}")
        return
    
    creator = VisualizationCreator(video_path, csv_path, output_path)
    
    try:
        success = creator.create_visualization()
        if success:
            print(f"\n✓ Visualization completed successfully!")
            print(f"Output: {creator.output_path}")
        else:
            print("✗ Visualization failed")
    except KeyboardInterrupt:
        print("\n処理が中断されました")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()