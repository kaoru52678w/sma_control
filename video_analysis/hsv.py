import cv2
import numpy as np
from .base import VideoAnalyzer

class HSV(VideoAnalyzer):
    def __init__(self, input_video, output_video=None, 
                 lower_hsv=(0, 0, 0), upper_hsv=(255, 255, 255)):
        super().__init__(input_video, output_video)
        self.lower_hsv = np.array(lower_hsv)
        self.upper_hsv = np.array(upper_hsv)
    
    def analyze_frame(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.lower_hsv, self.upper_hsv)
        result = cv2.bitwise_and(frame, frame, mask=mask)
        return result

class HSVInteractive:
    def __init__(self, input_video):
        self.input_video = input_video
        
    def nothing(self, x):
        pass
    
    def run(self):
        cv2.namedWindow("HSV Tuning")
        cv2.createTrackbar("LH", "HSV Tuning", 70, 255, self.nothing)
        cv2.createTrackbar("LS", "HSV Tuning", 90, 255, self.nothing)
        cv2.createTrackbar("LV", "HSV Tuning", 90, 255, self.nothing)
        cv2.createTrackbar("UH", "HSV Tuning", 110, 255, self.nothing)
        cv2.createTrackbar("US", "HSV Tuning", 255, 255, self.nothing)
        cv2.createTrackbar("UV", "HSV Tuning", 255, 255, self.nothing)
        
        cap = cv2.VideoCapture(self.input_video)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
                
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            lower_h = cv2.getTrackbarPos("LH", "HSV Tuning")
            lower_s = cv2.getTrackbarPos("LS", "HSV Tuning")
            lower_v = cv2.getTrackbarPos("LV", "HSV Tuning")
            upper_h = cv2.getTrackbarPos("UH", "HSV Tuning")
            upper_s = cv2.getTrackbarPos("US", "HSV Tuning")
            upper_v = cv2.getTrackbarPos("UV", "HSV Tuning")
            
            lower_bound = np.array([lower_h, lower_s, lower_v])
            upper_bound = np.array([upper_h, upper_s, upper_v])
            
            mask = cv2.inRange(hsv, lower_bound, upper_bound)
            result = cv2.bitwise_and(frame, frame, mask=mask)
            
            cv2.imshow("Original", frame)
            cv2.imshow("Mask", mask)
            cv2.imshow("Result", result)
            
            key = cv2.waitKey(30) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('p'):
                print(f"HSV Range: Lower({lower_h}, {lower_s}, {lower_v}) Upper({upper_h}, {upper_s}, {upper_v})")
        
        cap.release()
        cv2.destroyAllWindows()