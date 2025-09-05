import cv2
import numpy as np
import csv
import json
from datetime import datetime
from .base import VideoAnalyzer

class MarkerTracker(VideoAnalyzer):
    def __init__(self, input_video, output_video=None, 
                 lower_hsv=(20, 100, 100), upper_hsv=(30, 255, 255),
                 min_area=50, max_area=10000, show_trail=True):
        super().__init__(input_video, output_video)
        self.lower_hsv = np.array(lower_hsv)
        self.upper_hsv = np.array(upper_hsv)
        self.min_area = min_area
        self.max_area = max_area
        self.show_trail = show_trail
        
        self.trajectory = []
        self.previous_center = None
        self.trail_points = []
        self.max_trail_length = 50
        
    def preprocess_mask(self, mask):
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        return mask
        
    def find_best_marker(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_hsv, self.upper_hsv)
        mask = self.preprocess_mask(mask)
        
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return None, 0, None, mask
            
        valid_contours = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if self.min_area <= area <= self.max_area:
                valid_contours.append((contour, area))
        
        if not valid_contours:
            return None, 0, None, mask
            
        best_contour, best_area = max(valid_contours, key=lambda x: x[1])
        
        moments = cv2.moments(best_contour)
        if moments["m00"] == 0:
            return None, 0, None, mask
            
        cx = int(moments["m10"] / moments["m00"])
        cy = int(moments["m01"] / moments["m00"])
        
        return (cx, cy), best_area, best_contour, mask
    
    def calculate_motion(self, current_center):
        if not self.previous_center or not current_center:
            return 0, (0, 0), 0
            
        dx = current_center[0] - self.previous_center[0]
        dy = current_center[1] - self.previous_center[1]
        distance = np.sqrt(dx**2 + dy**2)
        
        if len(self.trajectory) >= 2:
            prev_velocity = self.trajectory[-1]['velocity']
            acceleration = distance - prev_velocity
        else:
            acceleration = 0
            
        return distance, (dx, dy), acceleration
    
    def draw_info(self, frame, center, area, velocity, acceleration):
        info_y = 30
        line_height = 30
        
        if center:
            cv2.putText(frame, f"Position: ({center[0]}, {center[1]})", 
                       (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            info_y += line_height
            
        cv2.putText(frame, f"Area: {area:.0f}", 
                   (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        info_y += line_height
        
        cv2.putText(frame, f"Velocity: {velocity:.2f} px/frame", 
                   (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        info_y += line_height
        
        cv2.putText(frame, f"Acceleration: {acceleration:.2f}", 
                   (10, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        cv2.putText(frame, f"Frame: {self.frame_count}/{self.total_frames}", 
                   (10, self.height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    def draw_marker(self, frame, center, contour):
        if center and contour is not None:
            cv2.circle(frame, center, 8, (0, 255, 0), -1)
            cv2.circle(frame, center, 12, (255, 255, 255), 2)
            cv2.drawContours(frame, [contour], -1, (0, 255, 255), 2)
    
    def draw_trail(self, frame):
        if self.show_trail and len(self.trail_points) > 1:
            for i in range(1, len(self.trail_points)):
                thickness = max(1, int(3 * i / len(self.trail_points)))
                cv2.line(frame, self.trail_points[i-1], self.trail_points[i], 
                        (255, 0, 0), thickness)
    
    def analyze_frame(self, frame):
        center, area, contour, mask = self.find_best_marker(frame)
        velocity, velocity_vector, acceleration = self.calculate_motion(center)
        
        result_frame = frame.copy()
        
        if center:
            self.trajectory.append({
                'frame': self.frame_count,
                'timestamp': self.frame_count / self.fps if self.fps > 0 else self.frame_count,
                'x': center[0],
                'y': center[1],
                'area': area,
                'velocity': velocity,
                'vx': velocity_vector[0],
                'vy': velocity_vector[1],
                'acceleration': acceleration
            })
            
            self.trail_points.append(center)
            if len(self.trail_points) > self.max_trail_length:
                self.trail_points.pop(0)
                
            self.draw_trail(result_frame)
            self.draw_marker(result_frame, center, contour)
            self.previous_center = center
        
        self.draw_info(result_frame, center, area, velocity, acceleration)
        
        return result_frame
    
    def save_data(self, csv_path=None, json_path=None):
        if not self.trajectory:
            print("No trajectory data to save")
            return
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if csv_path:
            with open(csv_path, 'w', newline='') as csvfile:
                fieldnames = ['frame', 'timestamp', 'x', 'y', 'area', 'velocity', 'vx', 'vy', 'acceleration']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.trajectory)
            print(f"CSV data saved to: {csv_path}")
        
        if json_path:
            data = {
                'metadata': {
                    'input_video': self.input_video,
                    'total_frames': len(self.trajectory),
                    'fps': self.fps,
                    'hsv_range': {
                        'lower': self.lower_hsv.tolist(),
                        'upper': self.upper_hsv.tolist()
                    },
                    'area_range': {'min': self.min_area, 'max': self.max_area},
                    'analysis_date': timestamp
                },
                'trajectory': self.trajectory,
                'statistics': self.get_statistics()
            }
            
            with open(json_path, 'w') as jsonfile:
                json.dump(data, jsonfile, indent=2)
            print(f"JSON data saved to: {json_path}")
    
    def get_statistics(self):
        if not self.trajectory:
            return {}
        
        velocities = [point['velocity'] for point in self.trajectory if point['velocity'] > 0]
        accelerations = [point['acceleration'] for point in self.trajectory]
        positions_x = [point['x'] for point in self.trajectory]
        positions_y = [point['y'] for point in self.trajectory]
        areas = [point['area'] for point in self.trajectory]
        
        stats = {
            'detection_rate': len(self.trajectory) / self.total_frames * 100 if self.total_frames > 0 else 0,
            'total_detections': len(self.trajectory),
            'total_distance': sum(velocities) if velocities else 0,
            'avg_velocity': np.mean(velocities) if velocities else 0,
            'max_velocity': max(velocities) if velocities else 0,
            'avg_acceleration': np.mean(accelerations) if accelerations else 0,
            'position_range': {
                'x': (min(positions_x), max(positions_x)) if positions_x else (0, 0),
                'y': (min(positions_y), max(positions_y)) if positions_y else (0, 0)
            },
            'area_stats': {
                'avg': np.mean(areas) if areas else 0,
                'min': min(areas) if areas else 0,
                'max': max(areas) if areas else 0
            }
        }
        
        return stats
    
    def print_summary(self):
        stats = self.get_statistics()
        print("\n=== Tracking Summary ===")
        print(f"Detection Rate: {stats['detection_rate']:.1f}%")
        print(f"Total Distance: {stats['total_distance']:.2f} pixels")
        print(f"Average Velocity: {stats['avg_velocity']:.2f} px/frame")
        print(f"Max Velocity: {stats['max_velocity']:.2f} px/frame")
        print(f"Position Range: X({stats['position_range']['x'][0]}-{stats['position_range']['x'][1]}), Y({stats['position_range']['y'][0]}-{stats['position_range']['y'][1]})")
        print("========================\n")