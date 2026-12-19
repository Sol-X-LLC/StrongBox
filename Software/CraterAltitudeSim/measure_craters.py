#!/usr/bin/env python3
"""Measure crater diameters in an image with OpenCV (v1, classical CV).

Pipeline: grayscale -> CLAHE -> blur -> Canny -> contours -> circularity /
area filter -> ellipse fit -> diameter in px, converted with a caller-supplied
ground scale. No scale, no metres: the caller owns calibration (altitude +
FOV, known target, stereo, etc.).

Usage:
  measure_craters.py IMAGE --meters-per-pixel 0.05 [--out annotated.png]
                     [--min-diameter-px 20] [--max-diameter-px 800]
Prints JSON list of {x, y, diameter_px, diameter_m, circularity}.
"""
import argparse, json, math, sys
import cv2
import numpy as np


def detect(gray, min_d, max_d):
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img = clahe.apply(gray)
    img = cv2.GaussianBlur(img, (5, 5), 0)
    edges = cv2.Canny(img, 40, 120)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_NONE)
    found = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < math.pi * (min_d / 2) ** 2 * 0.5:
            continue
        perim = cv2.arcLength(c, True)
        if perim == 0:
            continue
        circularity = 4 * math.pi * area / (perim * perim)
        if circularity < 0.55:
            continue
        (x, y), r = cv2.minEnclosingCircle(c)
        d = 2 * r
        if not (min_d <= d <= max_d):
            continue
        # Rim contours are arcs, not filled discs: require the contour to
        # actually trace a good fraction of the enclosing circle.
        if perim < 0.45 * math.pi * d:
            continue
        found.append({"x": float(x), "y": float(y), "diameter_px": float(d),
                      "circularity": float(circularity)})
    # Dedupe concentric detections, keep the most circular.
    found.sort(key=lambda f: -f["circularity"])
    kept = []
    for f in found:
        if any(math.hypot(f["x"] - k["x"], f["y"] - k["y"]) <
               0.5 * max(f["diameter_px"], k["diameter_px"]) for k in kept):
            continue
        kept.append(f)
    return sorted(kept, key=lambda f: -f["diameter_px"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--meters-per-pixel", type=float, required=True,
                    help="ground scale at the crater plane; caller-calibrated")
    ap.add_argument("--min-diameter-px", type=float, default=20)
    ap.add_argument("--max-diameter-px", type=float, default=2000)
    ap.add_argument("--out", help="write annotated image here")
    a = ap.parse_args()

    img = cv2.imread(a.image, cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f"cannot read {a.image}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    craters = detect(gray, a.min_diameter_px, a.max_diameter_px)
    for c in craters:
        c["diameter_m"] = c["diameter_px"] * a.meters_per_pixel
    if a.out:
        for c in craters:
            cv2.circle(img, (int(c["x"]), int(c["y"])),
                       int(c["diameter_px"] / 2), (0, 255, 0), 2)
            cv2.putText(img, f"{c['diameter_m']:.1f} m",
                        (int(c["x"]) + 5, int(c["y"])),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imwrite(a.out, img)
    print(json.dumps(craters, indent=2))


if __name__ == "__main__":
    main()
