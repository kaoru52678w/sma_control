import cv2
import numpy as np
import os
from abc import ABC, abstractmethod

class VideoAnalyzer(ABC):
    def __init__(self, input_video, output_video=None):
        self.input_video = input_video
        self.output_video = output_video
        self.cap = None
        self.out = None
        self.width = 0
        self.height = 0
        self.fps = 0
        self.total_frames = 0
        self.frame_count = 0
        
    def setup_capture(self):
        self.cap = cv2.VideoCapture(self.input_video)
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps = int(self.cap.get(cv2.CAP_PROP_FPS))
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
    def setup_writer(self, fourcc='mp4v'):
        if self.output_video:
            output_dir = os.path.dirname(self.output_video)
            os.makedirs(output_dir, exist_ok=True)
            fourcc_code = cv2.VideoWriter_fourcc(*fourcc)
            self.out = cv2.VideoWriter(self.output_video, fourcc_code, self.fps, (self.width, self.height))
    
    def show_progress(self):
        print(f"Processing frame {self.frame_count}/{self.total_frames}")
    
    @abstractmethod
    def analyze_frame(self, frame):
        pass
    
    def run(self):
        self.setup_capture()
        self.setup_writer()
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
                
            self.frame_count += 1
            self.show_progress()
            
            result_frame = self.analyze_frame(frame)
            
            if self.out and result_frame is not None:
                self.out.write(result_frame)
        
        self.cleanup()
    
    def cleanup(self):
        if self.cap:
            self.cap.release()
        if self.out:
            self.out.release()
        cv2.destroyAllWindows()