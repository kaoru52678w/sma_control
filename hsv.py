import cv2
import numpy as np
import sys

def nothing(x):
    pass

input_video = sys.argv[1] if len(sys.argv) > 1 else "cockroach.mp4"

cv2.namedWindow("HSV")
cv2.createTrackbar("LH", "HSV", 0, 179, nothing)
cv2.createTrackbar("LS", "HSV", 0, 255, nothing)
cv2.createTrackbar("LV", "HSV", 0, 255, nothing)
cv2.createTrackbar("UH", "HSV", 179, 179, nothing)
cv2.createTrackbar("US", "HSV", 255, 255, nothing)
cv2.createTrackbar("UV", "HSV", 255, 255, nothing)

cap = cv2.VideoCapture(input_video)

while True:
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue
    
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    lh = cv2.getTrackbarPos("LH", "HSV")
    ls = cv2.getTrackbarPos("LS", "HSV")
    lv = cv2.getTrackbarPos("LV", "HSV")
    uh = cv2.getTrackbarPos("UH", "HSV")
    us = cv2.getTrackbarPos("US", "HSV")
    uv = cv2.getTrackbarPos("UV", "HSV")
    
    lower = np.array([lh, ls, lv])
    upper = np.array([uh, us, uv])
    
    mask = cv2.inRange(hsv, lower, upper)
    result = cv2.bitwise_and(frame, frame, mask=mask)
    
    cv2.imshow("frame", frame)
    cv2.imshow("mask", mask)
    cv2.imshow("result", result)
    
    if cv2.waitKey(30) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()