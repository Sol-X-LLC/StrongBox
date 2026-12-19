#!/usr/bin/env python3
"""Synthetic crater field with known diameters, to validate the detector."""
import cv2
import numpy as np

rng = np.random.default_rng(7)
img = (120 + rng.normal(0, 6, (900, 1400))).clip(0, 255).astype(np.uint8)
truth = [(250, 250, 300), (700, 300, 180), (1100, 280, 120),
         (400, 650, 90), (850, 680, 240), (1220, 700, 60)]
for x, y, d in truth:
    r = d // 2
    cv2.circle(img, (x, y), r, 85, -1)                 # shadowed bowl
    cv2.ellipse(img, (x, y), (r, r), 0, 200, 340, 185, max(2, d // 40))  # lit rim
    cv2.ellipse(img, (x, y), (r, r), 0, 20, 160, 60, max(2, d // 40))    # shadow rim
img = cv2.GaussianBlur(img, (3, 3), 0)
cv2.imwrite("synthetic.png", img)
print("truth diameters px:", [d for _, _, d in truth])
