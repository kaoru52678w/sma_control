import cv2
import numpy as np
from .base import VideoAnalyzer

class Contour(VideoAnalyzer):
    def __init__(self, input_video, output_video, threshold=150, min_sides=4):
        super().__init__(input_video, output_video)
        self.threshold = threshold
        self.min_sides = min_sides
    
    def analyze_frame(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, self.threshold, 255, cv2.THRESH_BINARY_INV)
        
        contours, _ = cv2.findContours(binary, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        result = np.zeros_like(frame)
        
        for contour in contours:
            approx = cv2.approxPolyDP(contour, 0.01 * cv2.arcLength(contour, True), True)
            
            if len(approx) >= self.min_sides:
                cv2.drawContours(result, [contour], -1, (0, 255, 0), -1)
        
        return result