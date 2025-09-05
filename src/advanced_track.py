#!/usr/bin/env python3

import sys
import os
import cv2
import numpy as np
from datetime import datetime
from video_analysis import Threshold, Contour, HSV, MarkerTracker

class AdvancedTracker:
    def __init__(self, input_video, output_dir):
        self.input_video = input_video
        self.output_dir = output_dir
        self.base_name = os.path.splitext(os.path.basename(input_video))[0]
        
        # 出力パス設定
        self.outputs = {
            'threshold': f"{output_dir}/{self.base_name}_threshold.mp4",
            'contours': f"{output_dir}/{self.base_name}_contours.mp4", 
            'hsv': f"{output_dir}/{self.base_name}_hsv.mp4",
            'tracking': f"{output_dir}/{self.base_name}_tracking.mp4",
            'combined': f"{output_dir}/{self.base_name}_combined.mp4",
            'csv': f"{output_dir}/{self.base_name}_data.csv",
            'json': f"{output_dir}/{self.base_name}_data.json"
        }
        
        # 処理パラメータ
        self.params = {
            'threshold_min': 100,
            'threshold_max': 200,
            'contour_threshold': 150,
            'min_sides': 4,
            'hsv_lower': (68, 90, 88),
            'hsv_upper': (133, 255, 255),
            'min_area': 50,
            'max_area': 5000
        }
    
    def process_all(self):
        print(f"=== 高機能追跡解析開始 ===")
        print(f"入力動画: {self.input_video}")
        print(f"出力先: {self.output_dir}")
        print()
        
        print("1. 閾値処理を実行中...")
        threshold_processor = Threshold(
            self.input_video, 
            self.outputs['threshold'],
            min_threshold=self.params['threshold_min'],
            max_threshold=self.params['threshold_max']
        )
        threshold_processor.run()
        print(f"   出力: {self.outputs['threshold']}")
        
        print("\n2. 輪郭検出を実行中...")
        contour_processor = Contour(
            self.input_video,
            self.outputs['contours'], 
            threshold=self.params['contour_threshold'],
            min_sides=self.params['min_sides']
        )
        contour_processor.run()
        print(f"   出力: {self.outputs['contours']}")
        
        print("\n3. HSV色空間フィルタリング実行中...")
        hsv_processor = HSV(
            self.input_video,
            self.outputs['hsv'],
            lower_hsv=self.params['hsv_lower'],
            upper_hsv=self.params['hsv_upper']
        )
        hsv_processor.run()
        print(f"   出力: {self.outputs['hsv']}")
        
        print("\n4. マーカー追跡を実行中...")
        tracker = MarkerTracker(
            self.input_video,
            self.outputs['tracking'],
            lower_hsv=self.params['hsv_lower'],
            upper_hsv=self.params['hsv_upper'],
            min_area=self.params['min_area'],
            max_area=self.params['max_area'],
            show_trail=True
        )
        tracker.run()
        tracker.save_data(self.outputs['csv'], self.outputs['json'])
        print(f"   出力: {self.outputs['tracking']}")
        print(f"   データ: {self.outputs['csv']}, {self.outputs['json']}")
        
        print("\n5. 結合動画を作成中...")
        self.create_combined_video()
        print(f"   出力: {self.outputs['combined']}")
        
        print("\n6. 統計情報:")
        tracker.print_summary()
        
        print(f"\n=== 全処理完了 ===")
        print(f"全ファイルが {self.output_dir} に保存されました")
        
        return tracker.get_statistics()
    
    def create_combined_video(self):
        cap_original = cv2.VideoCapture(self.input_video)
        cap_threshold = cv2.VideoCapture(self.outputs['threshold'])
        cap_contours = cv2.VideoCapture(self.outputs['contours'])
        cap_hsv = cv2.VideoCapture(self.outputs['hsv'])
        cap_tracking = cv2.VideoCapture(self.outputs['tracking'])
        
        fps = int(cap_original.get(cv2.CAP_PROP_FPS))
        width = int(cap_original.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap_original.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap_original.get(cv2.CAP_PROP_FRAME_COUNT))
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(self.outputs['combined'], fourcc, fps, (width * 2, height * 2))
        
        frame_count = 0
        
        while True:
            ret_orig, frame_orig = cap_original.read()
            ret_thresh, frame_thresh = cap_threshold.read()
            ret_cont, frame_cont = cap_contours.read()
            ret_hsv, frame_hsv = cap_hsv.read()
            ret_track, frame_track = cap_tracking.read()
            
            if not all([ret_orig, ret_thresh, ret_cont, ret_hsv, ret_track]):
                break
            
            frame_count += 1
            if frame_count % 50 == 0:
                print(f"   結合中... {frame_count}/{total_frames}")
            
            self.add_title(frame_orig, "Original")
            self.add_title(frame_thresh, "Threshold")
            self.add_title(frame_cont, "Contours")
            self.add_title(frame_hsv, "HSV Filter")
            self.add_title(frame_track, "Tracking")
            
            top_row = np.hstack([frame_orig, frame_thresh])
            bottom_row = np.hstack([frame_cont, frame_track])
            combined = np.vstack([top_row, bottom_row])
            
            out.write(combined)
        
        for cap in [cap_original, cap_threshold, cap_contours, cap_hsv, cap_tracking]:
            cap.release()
        out.release()
    
    def add_title(self, frame, title):
        cv2.rectangle(frame, (0, 0), (200, 40), (0, 0, 0), -1)
        cv2.putText(frame, title, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

def main():
    if len(sys.argv) > 1:
        input_video = sys.argv[1]
    else:
        input_video = "/Users/kaoru/Projects/python_project/cockroach.mp4"
    
    if not os.path.exists(input_video):
        print(f"エラー: 動画ファイルが見つかりません: {input_video}")
        return
    
    output_dir = "/Users/kaoru/Projects/python_project/output"
    os.makedirs(output_dir, exist_ok=True)
    
    tracker = AdvancedTracker(input_video, output_dir)
    
    try:
        stats = tracker.process_all()
        
        print(f"\n=== 最終結果 ===")
        print(f"総移動距離: {stats['total_distance']:.2f} pixels")
        print(f"平均速度: {stats['avg_velocity']:.2f} px/frame")
        print(f"最大速度: {stats['max_velocity']:.2f} px/frame")
        
    except KeyboardInterrupt:
        print("\n処理が中断されました")
    except Exception as e:
        print(f"エラーが発生しました: {e}")

if __name__ == "__main__":
    main()