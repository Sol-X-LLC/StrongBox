# Crater CV — descent altitude

## Data sources (real catalogs / imagery)

Robbins Lunar Crater Database (USGS Astropedia / NASA PDS4), ~1.3M
craters, complete only above ~1-2 km diameter, CSV + shapefiles, 93 MB:
- Catalog page: https://astrogeology.usgs.gov/search/map/moon_crater_database_v1_robbins
- Direct download: https://astropedia.astrogeology.usgs.gov/download/Moon/Research/Craters/lunar_crater_database_robbins_2018
- PDS archive copy: https://pdsimage2.wr.usgs.gov/Individual_Investigations/moon_lro.kaguya_multi_craterdatabase_robbins_2018/

LROC (Lunar Reconnaissance Orbiter Camera) NAC/WAC imagery, for building
the site-specific small-crater catalog (target ~50 m floor; see results):
- LROC PDS archive (complete): https://pds.lroc.im-ldi.com/data
- LROC PDS archive search: https://data.im-ldi.com/mds.html
- LROC QuickMap (browse/search NACs by area, links to PDS downloads):
  https://quickmap.lroc.im-ldi.com (moved from quickmap.lroc.asu.edu)

Direct Robbins download from this VM failed (empty reply) Dec 19, 2026,
and a retry later the same day also failed — fetch elsewhere and drop
the CSV here, then pass `--robbins-csv PATH` (sim) or use sites.py
extract. Build the small-crater site catalog from LROC NAC frames of
the landing ellipse and pass `--site-catalog-csv PATH`.
No real Robbins/LROC data is bundled; nothing here fabricates it. The
catalogs in `catalogs/` are SYNTHETIC and labeled as such.

Implication: catalog-matched absolute altitude works in the high-altitude
regime (km-scale craters in frame). Below that, frame contains sub-km
craters absent from the catalog -> use tau / feature-scale tracking,
anchored by the last catalog fix (or an altimeter). For a known landing
site, pre-extract the local catalog subset; onboard matching is then a
small pattern-match (relative positions + diameter ratios), not a global
search. Site-specific small-crater catalog can be built from LROC NAC
imagery of the landing ellipse if low-altitude absolute fixes are needed.

## Mission profile update (Dec 19, 2026)
- Plan for Marius Hills lava tubes as primary site; Apollo 11 alternate.
  Final decision depends on rocket launches.
- Two solid rocket motors fire high up to slow the lander to ~100 mph
  (44.7 m/s) impact. So the CV altitude system's job is primarily the
  ignition trigger: absolute altitude accuracy at burn altitude matters
  most; terminal soft-landing precision does not. Ignition-altitude error
  converts to impact-velocity error via lunar gravity re-acceleration
  after burnout (g=1.62 m/s^2): every ~10 m/s of extra fall velocity is
  ~6 s / ~300 m of extra fall near impact speed.

## Descent / ignition simulation (simulate_descent.py, Dec 19, 2026)

Mission model per Blaze: start 100 km circular low lunar orbit
(v_circ ~1634 m/s, period ~118 min); **SpaceX does the deorbit burn**
and delivers the descent trajectory; StrongBox only ignites two class O
solid motors (20,480-40,960 N.s each) at the correct altitude for
~100 mph (44.7 m/s) impact. All-up mass and handoff velocity are
unknown -- "assume they provide a burn that's somewhere between impact
and straight vertical" -- so handoff speed / flight-path angle / mass /
motor impulse / burn time / Isp are all adjustable parameters with
illustrative defaults (800 m/s @ 45 deg, 70 kg, 2x24,000 N.s, 7 s,
Isp 220 s). Defaults are assumptions, not requirements.

Run:
  .venv/bin/python simulate_descent.py --site marius_hills
  .venv/bin/python simulate_descent.py --site apollo11
  .venv/bin/python simulate_descent.py --no-site-catalog \
      --outdir sim_output   # Robbins-only baseline
  .venv/bin/python simulate_descent.py --delivered-speed-ms 1600 \
      --flight-path-angle-deg 10   # near-ballistic handoff: watch it fail

Outputs in sim_output_<site>/ (sim_output/ for the baseline):
descent.mp4 (annotated camera + HUD with site name/coords),
altitude.png (true vs estimated altitude, error %, velocity,
attitude/CO2), log.csv (per-frame truth vs estimate, site column),
summary.json (includes site + catalog provenance).

How it works: synthetic crater field rendered nadir with pinhole
scaling (d_px = f_px*D/h; sim 1280x720, f=1000 px = 3000 px at 3840
wide, ~65 deg HFOV), detector v1 measures craters, detections matched
to catalogued craters (D>=2 km, Robbins-like), altitude = median
f*D/d with diameter calibration, complementary-filtered with
dead reckoning on the delivered vertical-velocity profile between
fixes; tau = d/d_dot logged. Required ignition altitude is solved
from the motor model (thrust opposite velocity vector -- NOT purely
vertical; at 45 deg FPA the thrust axis is 45 deg from vertical, and
CO2 thrusters cannot counter misalignment), mass loss via Isp,
gravity during burn, ballistic fall after burnout. Anchor: burnout
near 0 vertical velocity needs h = 44.7^2/(2*1.62) ~= 617 m of fall.

Headline results (default run, seed 7):
- Catalog altitude median |err|: 5.4% (>50 km), 2.0% (20-50 km),
  7.2% (5-20 km). Matching viable from 100 km; lowest catalog match
  8.4 km -- below that no >=2 km crater is measurable in frame at
  f=1000 px, so ignition at ~2.6 km relies on dead reckoning + tau.
- Solved ignition altitude 2635 m (burnout 529 m @ 17 m/s, impact
  44.7 m/s). Actual trigger fired at true 3384 m (+749 m error from
  estimate bias at last fix + dead reckoning) -> impact 67 m/s
  (150 mph). Sensitivity: +/-100 m ignition error -> 40.8/48.3 m/s;
  +500 m -> 60.5 m/s; -500 m -> 18 m/s (burnout near ground);
  -1000 m -> 405 m/s (burn cannot complete). Ignition accuracy of
  order +/-100 m is needed; current detector/catalog chain does not
  deliver that at ignition altitude.
- With a site-specific small-crater catalog (--site-catalog-min-m 200,
  LROC NAC-style): last fix 4.6 km, trigger error +76 m, impact
  47.4 m/s (106 mph) in that first run. Site catalog (or altimeter
  fusion) looks necessary, not optional. NOTE: superseded by the
  per-site catalog runs below -- that first field was concentrated
  along the track; with a uniform 50 km-radius site catalog and
  seed sensitivity, a 200 m floor does NOT reliably deliver
  +/-100 m. A ~50 m floor does (in sim).
- Motor sufficiency: default case dv available 825 vs required
  ~768 m/s (margin +57, max mass 74 kg). Propellant 11.1 kg/motor,
  22.2 kg total -- vs the old 27 kg cube figure, motors dominate mass.
  Handoff sweep (dv to cancel to 44.7 m/s vertical, impulse at 70 kg):
  1600 m/s @10 deg -> 1593 m/s, 111 kN.s, two O insufficient;
  1200 @30 -> 1178, 82 kN.s, top-end pair only; 800 @45 -> 769,
  54 kN.s, mid/upper pair feasible; 500 @60 -> 462, 32 kN.s;
  300 @75 -> 257, 18 kN.s. Pure ballistic deorbit (~1650 m/s) is
  NOT enough motor at 70 kg (max mass ~42 kg).

## Landing-site small-crater catalogs (Dec 19, 2026)

`--site {marius_hills,apollo11}` (default marius_hills, the planning
baseline; Apollo 11 alternate; final decision open). Site name/coords
flow into the HUD, log.csv, summary.json, plot title, and console.
Site runs default to a small-crater site catalog at D >= 200 m within
50 km of the site (`--site-catalog-min-m`, `--site-catalog-radius-km`;
`--no-site-catalog` = Robbins-only baseline). Catalogs are written to
`catalogs/<site>_site_catalog.csv`.

Catalog provenance, in priority order:
1. `--robbins-csv PATH`: real Robbins CSV; the 50 km site subset is
   extracted (sites.py `extract`/`load_small_catalog`) and merged.
2. `--site-catalog-csv PATH`: user small-crater catalog (lat/lon/
   diameter_m columns, e.g. built from LROC NAC imagery of the
   landing ellipse); replaces the synthetic layer.
3. Otherwise a SYNTHETIC catalog is generated per site (seeded,
   site-specific seed offset): power-law diameters, uniform in the
   50 km disc, Gaussian terrain-relief elevations. The CSV header
   says SYNTHETIC and every row is tagged `source=synthetic_site`.
   It is NOT real crater data for either site. Per-site illustrative
   parameters (sites.py, NOT measured): Marius Hills density_scale
   0.7 (younger volcanic resurfacing), relief sigma 120 m (domes/
   rilles -- rendered craters sit at their elevation, so the
   flat-plane estimator eats that error); Apollo 11 density_scale
   1.0, relief sigma 25 m (flat mare). Base density 0.20/km2 at
   D >= 200 m keeps the sim's enriched-field regime; it is an
   assumption to replace with measured LROC counts, not a site fact.

To drop in real data: fetch the Robbins CSV elsewhere (download from
this VM failed twice Dec 19, 2026), build the small-crater catalog
from LROC NAC frames of the landing ellipse down to the smallest
reliably measurable diameter, then run with `--robbins-csv` and
`--site-catalog-csv`. No code change needed.

Results, default profile + CO2 attitude on, seed 7, 200 m catalog:

| run | catalog rows | last fix | trigger err | impact |
|---|---|---|---|---|
| Marius Hills | 1,100 synthetic | 5,410 m (1 match) | +304 m | 55.0 m/s (123 mph) |
| Apollo 11 | 1,571 synthetic | 2,503 m (1 match) | -29 m | 43.8 m/s (98 mph) |
| Marius, no site catalog | 0 | 8,386 m | +427 m | 58.6 m/s (131 mph) |

Median |altitude err| by regime (Marius / Apollo): >50 km 3.9/3.3%,
20-50 km 7.0/12.1%, 5-20 km 4.0/6.9%, 1-5 km --/4.5% (Marius gets
no catalog estimate below 5.4 km at this density). CO2 use 40 g in
all runs (attitude is not the differentiator; catalog fixes are).

Seed sensitivity (seeds 7-11, same everything else): trigger error
Marius +304/+183/+715/-61/+513 m (median +304), Apollo
-29/+416/+345/+15/+424 m (median +345). Single-seed site comparisons
are luck-dominated: at a 200 m floor and this density, the footprint
at ignition altitude (~3.3x1.9 km) contains ~1 catalogued crater, so
the last fix is a coin flip. The site catalog helps vs baseline but
does not reliably deliver the needed ~+/-100 m.

Catalog floor is the lever (seed 7): at D >= 100 m, Marius -101 m /
91 mph, Apollo -32 m / 98 mph; at D >= 50 m, Marius +4 m / 101 mph
(last fix 2,619 m, 6 matches), Apollo -40 m / 97 mph (7 matches).
Recommendation: build the real site catalog to ~50 m if LROC NAC
resolution/identification supports it, and/or fuse an altimeter;
do not rely on a 200 m catalog alone. Wider/multi-camera coverage
(12 FX2s) would also raise matches per frame -- not yet modeled
(single camera).

## CO2 attitude control in the sim (Dec 19, 2026)

Blaze: "Using four CO2 cold gas thrusters for attitude control."
Design on record (Dec 13, Hardware/ThrusterBlockDesign.md) is four
corner blocks x three nozzles (up/down/tangential) = 12 thrusters,
~1.9 N each at 20 C, ~1.1 N.m pitch/roll, ~1.34 N.m yaw, one dedicated
2.5 lb (1.134 kg) bottle, normally-closed valves. The sim parameterizes
blocks / nozzles-per-block / thrusters-firing-per-axis / thrust / moment
arm so both readings run; default = Dec 13 four-block design
(2 firing/axis x 1.9 N x 0.29 m = 1.10 N.m). Literal four thrusters
(1 firing/axis) = 0.55 N.m. --no-attitude restores perfect-attitude
behavior (regression-checked at introduction: default impact back to
67.0 m/s; numbers have since moved with per-site seeds/density).

Model: pitch-plane rigid body (inertia default solid-cube (1/6) m a^2
= 2.92 kg.m2 at 70 kg / 0.5 m, illustrative -- two class O motors are
long, real I may be several x; slew time ~sqrt(I), hold capability is
torque balance and I-independent). PID controller (wn 2.5 rad/s,
zeta 0.9, integral factor 0.5, 0.1 deg deadband, 50 ms valve latency,
20 ms min on-time) slews thrust axis opposite the velocity vector
(45 deg from vertical default) starting at 20 km altitude, holds
through the burn. Attitude error rotates the thrust vector in the burn
integration. Disturbance = thrust-line misalignment torque
(F_motor x offset; 6857 N default). CO2 mass flow at Isp 65 s assumed,
duty-cycle throttling, constant bottle thrust (no pressure/temperature
decay modeled). Gravity-gradient torque ~1e-5 N.m, neglected.

Headline results (default run):
- (a) Slew: 20 deg initial error + 1 deg/s settles in 5.9 s, 29.6 s
  available from 20 km slew start to ignition; attitude error at
  ignition 0.11 deg. Even 90 deg initial error settles in 10.9 s.
  Slew is NOT the constraint.
- (b) Burn hold: max holdable misalignment = torque/F = 0.16 mm at
  6857 N (design config) or 0.08 mm (literal four thrusters) --
  consistent with the Dec 13 ~0.3 mm-at-5000 N warning, and tighter
  at class O pair thrust. At 0.1 mm: max burn attitude error 1.5 deg,
  impact effect +0.11 m/s vs perfect attitude. At 0.3 mm (2.06 N.m
  disturbance vs 1.10 N.m authority): controller saturates 97%, vehicle
  tumbles (243 deg), impact ~759 m/s -- loss of vehicle. 1/3 mm worse.
  Thrust-line alignment to ~0.1 mm class, or TVC/jet vanes, is a hard
  requirement; CO2 cannot save a misaligned solid.
- Controller bandwidth matters as much as torque: at 0.1 mm, wn 0.8
  rad/s -> 14.4 deg transient, impact 142 m/s (pure PD without
  integral: 21 deg steady error); wn 1.5 -> 4.1 deg/47 m/s; wn 2.5 ->
  1.5 deg/45 m/s; wn 4 -> 0.6 deg. Sensor rate + valve latency must
  support ~2.5 rad/s loop.
- (c) CO2 budget: 14 g pre-ignition + 26 g burn = 40 g of 1134 g
  bottle (3.5%). Bottle is NOT the constraint for one descent; margin
  covers limit-cycling, colder bottle, and retries of the slew.
- Config comparison: literal 4 thrusters slew nearly as fast (6.4 s)
  but holdable misalignment halves to 0.08 mm and there is no
  redundancy / no yaw+pitch+roll coverage from 4 single nozzles.
  Four blocks is the right reading of the design.
- Site-catalog runs with attitude (see site section above):
  attitude is a second-order term IF misalignment <=0.1 mm and
  bandwidth is adequate; altitude estimation / last-fix luck
  remains the dominant error.

Caveats: pitch-plane only (yaw/roll coupling, CG shift as propellant
burns, plume impingement, structural flex not modeled); camera
rendering stays nadir even though 45 deg thrust-axis attitude tilts a
body-fixed camera -- slew-start timing vs imaging geometry (or camera
placement/gimbal) is an open design trade; tumble-case impact numbers
are indicative only (model breaks once attitude is lost).

Limitations: synthetic terrain and SYNTHETIC site catalogs (density/
relief parameters illustrative, not measured site properties),
enriched crater density, no real Robbins or LROC data yet, matching
uses projected truth positions (optimistic vs real pattern
matching), detector diameter calibration tuned on synthetic
rendering (recalibrate on real imagery), delivered profile is a
constant-FPA energy model not a real ephemeris, fixed thrust
direction, terrain relief only as per-crater elevation offsets (no
occlusion/shadowing; Marius Hills domes/rilles will add more error
than modeled), no MJPEG artifacts, single camera (12-camera
coverage not modeled), single-seed results are luck-dominated --
use the seed-sensitivity numbers, not one run.
