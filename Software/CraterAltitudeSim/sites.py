#!/usr/bin/env python3
"""Candidate landing sites + crater catalog extraction / generation.

Longitudes are 0-360 deg East (Robbins catalog convention), so Marius
Hills is 303.230 E, not -56.770.

Two catalog layers are supported:

1. Robbins Lunar Crater Database subset (real data, D >~ 1-2 km
   completeness): ``extract()`` pulls craters within a radius of a site
   from a Robbins CSV the user supplies. The Robbins download from this
   VM failed (empty reply) on 2026-12-19 and a retry the same day also
   failed, so no real Robbins CSV is bundled here. Drop the CSV in and
   pass its path; nothing in this module fabricates Robbins rows.

2. Site-specific SMALL-crater catalog (D down to ~200 m, the regime
   Robbins misses and the ignition trigger needs): either a user CSV
   built from LROC NAC imagery of the landing ellipse
   (lat/lon/diameter columns), or -- until that exists -- a clearly
   labeled SYNTHETIC catalog generated per site with a seeded RNG.
   Synthetic rows carry ``source="synthetic_site"`` and written CSVs
   carry a ``# SYNTHETIC`` header. Synthetic density/relief parameters
   below are ILLUSTRATIVE assumptions for exercising the estimator,
   not measured site properties.

CLI (legacy form still works):
  sites.py CATALOG.csv SITE [radius_km]          # Robbins subset extract
  sites.py generate SITE [out.csv] [--min-m 200] # synthetic site catalog
  sites.py build SITE [out.csv] [--robbins CSV] [--small CSV]
"""
import csv
import math
import os
import random
import sys

SITES = {
    "marius_hills": {
        "name": "Marius Hills lava tubes",
        "lat": 14.091, "lon": 303.230,
        "role": "planning baseline (final site decision open, "
                "depends on rocket launches)",
        "note": "Marius Hills Hole skylight, ~58x49 m pit",
        "terrain": "volcanic domes and rilles; real relief, flat-plane "
                   "altitude assumption will incur error",
        # Illustrative synthetic-catalog parameters (NOT measured):
        # younger volcanic resurfacing -> fewer small impact craters
        # than old mare; larger terrain relief.
        "density_scale": 0.7,
        "terrain_relief_sigma_m": 120.0,
        "seed_offset": 101,
    },
    "apollo11": {
        "name": "Apollo 11 (Tranquility Base)",
        "lat": 0.67416, "lon": 23.47314,
        "role": "alternate (final site decision open, depends on "
                "rocket launches)",
        "note": "Tranquility Base LM, Mare Tranquillitatis; "
                "heritage-site sensitivity may constrain targeting",
        "terrain": "flat mare, well mapped; flat-plane assumption "
                   "holds better, lower crater density than highlands",
        # Illustrative synthetic-catalog parameters (NOT measured).
        "density_scale": 1.0,
        "terrain_relief_sigma_m": 25.0,
        "seed_offset": 202,
    },
}
MOON_R_KM = 1737.4

# Illustrative cumulative density of D >= 200 m craters used for the
# synthetic site catalogs, before the per-site density_scale. The sim's
# crater field is enriched vs the real Moon (see README); this number
# keeps the synthetic catalog in the same enriched regime so the
# estimator is exercised the same way. It is NOT a measured density
# for either site.
SYNTHETIC_BASE_DENSITY_PER_KM2 = 0.20  # at D >= 200 m, density_scale=1
SYNTHETIC_DIAMETER_EXPONENT = 1.8      # cumulative N(>D) ~ D^-1.8


def _row_lat_lon_dia_m(row):
    """Parse one catalog row (Robbins or user small-crater CSV).

    Accepts LATITUDE/LAT/lat, LONGITUDE/LON/lon, and diameter as
    DIAMETER/DIAM/diameter_km (km) or diameter_m (m). Returns
    (lat, lon_0_360, diameter_m) or None if unparseable."""
    def pick(*keys):
        for k in keys:
            v = row.get(k)
            if v not in (None, ""):
                return v
        return None
    try:
        lat = float(pick("LATITUDE", "LAT", "lat"))
        lon = float(pick("LONGITUDE", "LON", "lon")) % 360.0
        dia_m = pick("diameter_m", "DIAMETER_M")
        if dia_m is not None:
            dia_m = float(dia_m)
        else:
            dia_m = float(pick("DIAMETER", "DIAM", "diameter_km")) * 1000.0
    except (TypeError, ValueError):
        return None
    return lat, lon, dia_m


def _read_csv_rows(csv_path):
    """DictReader rows, skipping leading '#' comment lines (the
    synthetic catalogs written here carry a comment header)."""
    with open(csv_path, newline="") as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def local_offsets_m(lat, lon, site):
    """(east_m, north_m) of a point relative to the site centre,
    flat-Moon approximation (fine within the 50 km catalog radius)."""
    s = SITES[site]
    north = math.radians(lat - s["lat"]) * MOON_R_KM * 1000.0
    dlon = (lon - s["lon"] + 540.0) % 360.0 - 180.0
    east = (math.radians(dlon) * MOON_R_KM * 1000.0
            * math.cos(math.radians(s["lat"])))
    return east, north


def extract(csv_path, site, radius_km=50.0, min_diameter_km=0.0):
    """Robbins subset within radius_km of a site.

    Returns rows {lat, lon, diameter_km} (legacy shape)."""
    rows = []
    for row in _read_csv_rows(csv_path):
        parsed = _row_lat_lon_dia_m(row)
        if parsed is None:
            continue
        lat, lon, dia_m = parsed
        east, north = local_offsets_m(lat, lon, site)
        if math.hypot(east, north) <= radius_km * 1000.0 \
                and dia_m >= min_diameter_km * 1000.0:
            rows.append({"lat": lat, "lon": lon,
                         "diameter_km": dia_m / 1000.0})
    return rows


def load_small_catalog(csv_path, site, radius_km=50.0,
                       min_diameter_m=0.0, source="user_small_catalog"):
    """Load a user small-crater catalog CSV (e.g. from LROC NAC),
    keeping rows within radius_km of the site. Returns unified rows
    {lat, lon, diameter_m, east_m, north_m, elevation_m, source}."""
    rows = []
    for row in _read_csv_rows(csv_path):
        parsed = _row_lat_lon_dia_m(row)
        if parsed is None:
            continue
        lat, lon, dia_m = parsed
        east, north = local_offsets_m(lat, lon, site)
        if math.hypot(east, north) > radius_km * 1000.0 \
                or dia_m < min_diameter_m:
            continue
        try:
            elev = float(row.get("elevation_m") or 0.0)
        except ValueError:
            elev = 0.0
        rows.append({"lat": lat, "lon": lon, "diameter_m": dia_m,
                     "east_m": east, "north_m": north,
                     "elevation_m": elev,
                     "source": row.get("source") or source})
    return rows


def synthetic_site_catalog(site, min_diameter_m=200.0,
                           max_diameter_m=2000.0, radius_km=50.0,
                           seed=7, density_scale=None):
    """Generate a SYNTHETIC small-crater catalog for a site.

    Seeded (seed + per-site offset) so Marius Hills and Apollo 11 get
    different, reproducible fields. Diameters follow a cumulative
    power law between min/max; positions uniform in the catalog disc;
    elevation_m is Gaussian terrain relief with the site's illustrative
    sigma. Every row is tagged source='synthetic_site'. This is NOT
    real crater data for either site."""
    s = SITES[site]
    rng = random.Random(seed + s["seed_offset"])
    if density_scale is None:
        density_scale = s["density_scale"]
    # Density is quoted at D >= 200 m; scale it to the requested
    # minimum diameter via the same power law.
    density = (SYNTHETIC_BASE_DENSITY_PER_KM2 * density_scale
               * (200.0 / min_diameter_m) ** SYNTHETIC_DIAMETER_EXPONENT)
    n = int(round(density * math.pi * radius_km ** 2))
    rows = []
    for _ in range(n):
        # Diameter: inverse-CDF power law, truncated at max.
        for _try in range(20):
            u = rng.random()
            d = min_diameter_m * (1.0 - u) ** (
                -1.0 / SYNTHETIC_DIAMETER_EXPONENT)
            if d <= max_diameter_m:
                break
        d = min(d, max_diameter_m)
        r = radius_km * 1000.0 * math.sqrt(rng.random())
        theta = rng.uniform(0.0, 2.0 * math.pi)
        east, north = r * math.cos(theta), r * math.sin(theta)
        lat = s["lat"] + math.degrees(north / (MOON_R_KM * 1000.0))
        lon = (s["lon"] + math.degrees(
            east / (MOON_R_KM * 1000.0
                    * math.cos(math.radians(s["lat"]))))) % 360.0
        rows.append({
            "lat": lat, "lon": lon, "diameter_m": d,
            "east_m": east, "north_m": north,
            "elevation_m": rng.gauss(0.0, s["terrain_relief_sigma_m"]),
            "source": "synthetic_site",
        })
    rows.sort(key=lambda r: -r["diameter_m"])
    return rows


def merge_catalogs(*row_sets):
    """Merge unified catalog rows, dropping near-duplicates (same
    position within 25 m and diameter within 10%). Earlier sets win,
    so pass real data before synthetic."""
    merged = []
    for rows in row_sets:
        for row in rows:
            dup = any(
                math.hypot(row["east_m"] - m["east_m"],
                           row["north_m"] - m["north_m"]) < 25.0
                and abs(row["diameter_m"] / m["diameter_m"] - 1) < 0.10
                for m in merged)
            if not dup:
                merged.append(row)
    return merged


def build_site_catalog(site, min_diameter_m=200.0, radius_km=50.0,
                       seed=7, robbins_csv=None, small_catalog_csv=None,
                       density_scale=None):
    """Assemble the site catalog the sim matches against.

    Real data wins where provided: Robbins subset (D >= ~1-2 km layer)
    and/or a user small-crater CSV. Whatever layer is missing is
    filled with the labeled synthetic catalog so the sim always runs;
    provenance is returned explicitly so synthetic rows can never be
    mistaken for real ones. Returns (rows, provenance_dict)."""
    s = SITES[site]
    layers, provenance = [], {"site": site, "site_name": s["name"],
                              "lat": s["lat"], "lon": s["lon"],
                              "radius_km": radius_km,
                              "min_diameter_m": min_diameter_m,
                              "layers": {}}
    if robbins_csv:
        rob = load_small_catalog(robbins_csv, site, radius_km,
                                 min_diameter_m, source="robbins")
        layers.append(rob)
        provenance["layers"]["robbins"] = {
            "path": robbins_csv, "rows": len(rob), "real_data": True}
    if small_catalog_csv:
        small = load_small_catalog(small_catalog_csv, site, radius_km,
                                   min_diameter_m)
        layers.append(small)
        provenance["layers"]["user_small_catalog"] = {
            "path": small_catalog_csv, "rows": len(small),
            "real_data": True}
    if not small_catalog_csv:
        synth = synthetic_site_catalog(site, min_diameter_m,
                                       radius_km=radius_km, seed=seed,
                                       density_scale=density_scale)
        layers.append(synth)
        provenance["layers"]["synthetic_site"] = {
            "rows": len(synth), "real_data": False,
            "warning": "SYNTHETIC small-crater catalog (seeded, "
                       "illustrative density/relief) -- NOT real "
                       "crater data; replace with an LROC NAC-derived "
                       "catalog for flight use"}
    rows = merge_catalogs(*layers)
    provenance["total_rows"] = len(rows)
    provenance["synthetic"] = not small_catalog_csv
    return rows, provenance


def write_catalog_csv(path, rows, provenance):
    """Write unified catalog rows to CSV with a provenance header.
    Synthetic catalogs are labeled in the header AND per-row source."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        if provenance.get("synthetic"):
            f.write("# SYNTHETIC SITE CRATER CATALOG -- generated, "
                    "NOT real crater data.\n")
            f.write("# Replace with an LROC NAC-derived catalog "
                    "(lat/lon/diameter_m) for flight use.\n")
        f.write(f"# site={provenance['site']} "
                f"({provenance['site_name']}) "
                f"lat={provenance['lat']} lon={provenance['lon']} "
                f"(0-360 E) radius_km={provenance['radius_km']} "
                f"min_diameter_m={provenance['min_diameter_m']}\n")
        for name, layer in provenance["layers"].items():
            f.write(f"# layer {name}: {layer}\n")
        w = csv.writer(f)
        w.writerow(["lat", "lon", "diameter_m", "east_m", "north_m",
                    "elevation_m", "source"])
        for r in rows:
            w.writerow([f"{r['lat']:.6f}", f"{r['lon']:.6f}",
                        f"{r['diameter_m']:.1f}", f"{r['east_m']:.1f}",
                        f"{r['north_m']:.1f}",
                        f"{r.get('elevation_m', 0.0):.1f}", r["source"]])
    return path


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv and argv[0] in ("generate", "build"):
        cmd, site = argv[0], argv[1]
        out = argv[2] if len(argv) > 2 and not argv[2].startswith("-") \
            else f"catalogs/{site}_site_catalog.csv"
        opts = argv[3:] if out == (argv[2] if len(argv) > 2 else None) \
            else argv[2:]
        kw = {}
        it = iter(opts)
        for tok in it:
            if tok == "--min-m":
                kw["min_diameter_m"] = float(next(it))
            elif tok == "--radius-km":
                kw["radius_km"] = float(next(it))
            elif tok == "--seed":
                kw["seed"] = int(next(it))
            elif tok == "--robbins":
                kw["robbins_csv"] = next(it)
            elif tok == "--small":
                kw["small_catalog_csv"] = next(it)
        rows, prov = build_site_catalog(site, **kw)
        write_catalog_csv(out, rows, prov)
        print(f"{site}: {len(rows)} catalog rows -> {out} "
              f"(synthetic={prov['synthetic']}, layers="
              f"{ {k: v['rows'] for k, v in prov['layers'].items()} })")
    elif len(argv) >= 2:
        r = float(argv[2]) if len(argv) > 2 else 50.0
        out_rows = extract(argv[0], argv[1], r)
        print(f"{len(out_rows)} craters within {r} km of {argv[1]}")
        for row in sorted(out_rows, key=lambda x: -x["diameter_km"])[:20]:
            print(row)
    else:
        print(SITES)
        sys.exit("usage: sites.py CATALOG.csv SITE [radius_km] | "
                 "sites.py generate|build SITE [out.csv] [--min-m M] "
                 "[--robbins CSV] [--small CSV]")
