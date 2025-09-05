import cv2
import numpy as np
from .base import VideoAnalyzer

class Threshold(VideoAnalyzer):
    def __init__(self, input_video, output_video, min_threshold=100, max_threshold=200):
        super().__init__(input_video, output_video)
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
    
    def analyze_frame(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        _, mask_min = cv2.threshold(gray, self.min_threshold, 255, cv2.THRESH_BINARY)
        _, mask_max = cv2.threshold(gray, self.max_threshold, 255, cv2.THRESH_BINARY_INV)
        
        combined_mask = cv2.bitwise_and(mask_min, mask_max)
        result = cv2.cvtColor(combined_mask, cv2.COLOR_GRAY2BGR)
        
        return result