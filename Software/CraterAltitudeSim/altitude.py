#!/usr/bin/env python3
"""Altitude from crater apparent size (pinhole model).

For a crater of known real diameter D (m) imaged at d pixels with focal
length f in pixels, slant range to the crater plane is:

    range = f * D / d

Altitude above the plane = range * cos(off-nadir angle of the crater).
With several catalogued craters, take the median and report spread as a
sanity check. Without a known D, only *relative* altitude and time-to-
contact (tau) are observable:

    tau = d / d_dot        (seconds to impact at constant descent rate)
    range(t2)/range(t1) = d(t1)/d(t2)

Calibration requirements (per FX2 + lens, locked focus/zoom/aperture):
intrinsics from checkerboard/ChArUco at the exact streaming mode
(3840x2160 MJPEG) -> f_px, principal point, distortion. Undistort before
measuring d, or fit ellipses and correct. Extrinsics: camera boresight
vs lander nadir, for the cos() term and multi-camera fusion.
"""
import math
import statistics


def range_from_crater(focal_px, diameter_m, diameter_px):
    return focal_px * diameter_m / diameter_px


def altitude_estimates(focal_px, craters):
    """craters: iterable of (diameter_m, diameter_px, off_nadir_deg)."""
    alts = [range_from_crater(focal_px, D, d) * math.cos(math.radians(a))
            for D, d, a in craters]
    return {"altitude_m": statistics.median(alts),
            "spread_m": (max(alts) - min(alts)) if len(alts) > 1 else 0.0,
            "n": len(alts), "all_m": alts}


def time_to_contact(diameter_px, diameter_px_per_s):
    """Tau from crater growth rate; needs no catalog, no calibration
    beyond a clock. Constant-velocity assumption."""
    return diameter_px / diameter_px_per_s


if __name__ == "__main__":
    # Worked example: f=3000 px, three catalogued craters.
    est = altitude_estimates(3000, [(100, 60, 0), (50, 31, 5), (200, 118, 10)])
    print(est)
    print("tau example (s):", time_to_contact(60, 6))
