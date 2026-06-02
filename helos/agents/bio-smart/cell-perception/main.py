# cell_perception/main.py

import cv2

def run(frame):
    # Placeholder: simple edge detection as perception
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 100, 200)
    return edges

if __name__ == "__main__":
    import sys, numpy as np
    # Expect a path to an image file for testing
    img = cv2.imread(sys.argv[1])
    result = run(img)
    cv2.imwrite("edges.png", result)
    print("edges saved")
