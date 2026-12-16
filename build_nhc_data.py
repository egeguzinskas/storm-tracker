"""Turn NHC's HURDAT2 Atlantic best-track file into a small JSON summary for storms.html.

Usage:  python3 build_nhc_data.py
Input:  data/hurdat2-atlantic.txt  (from https://www.nhc.noaa.gov/data/hurdat/)
Output: data/nhc_summary.json
"""
import json, math, os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "hurdat2-atlantic.txt")
OUT = os.path.join(HERE, "data", "nhc_summary.json")

BOCA = (26.37, -80.10)
NEAR_MILES = 100
MODERN = 1966          # first full season with routine satellite coverage
TROPICAL = {"TD", "TS", "HU", "SD", "SS"}
FEATURED = [("ANDREW", 1992), ("WILMA", 2005), ("KATRINA", 2005), ("IRMA", 2017),
            ("IAN", 2022), ("MILTON", 2024), ("MELISSA", 2025)]


def kt_to_mph(kt):
    return round(kt * 1.15078)


def cat(kt):
    """Saffir-Simpson from knots: -1 TD, 0 TS, 1-5 hurricane."""
    if kt < 34: return -1
    if kt < 64: return 0
    if kt < 83: return 1
    if kt < 96: return 2
    if kt < 113: return 3
    if kt < 137: return 4
    return 5


def miles(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def coord(s):
    s = s.strip()
    v = float(s[:-1])
    return -v if s[-1] in "SW" else v


def parse():
    storms, cur = [], None
    for line in open(SRC):
        f = [x.strip() for x in line.split(",")]
        if f[0][:2].isalpha():
            cur = {"id": f[0], "name": f[1].title(), "year": int(f[0][4:8]), "pts": []}
            storms.append(cur)
        elif len(f) > 7:
            d = f[0]
            cur["pts"].append({
                "date": date(int(d[:4]), int(d[4:6]), int(d[6:8])), "hour": int(f[1][:2]),
                "rec": f[2], "status": f[3], "lat": coord(f[4]), "lon": coord(f[5]),
                "wind": int(f[6]), "pres": int(f[7]),
            })
    return storms


def main():
    storms = parse()
    first_year, last_year = storms[0]["year"], storms[-1]["year"]
    years = {y: {"named": 0, "hurricanes": 0, "major": 0} for y in range(first_year, last_year + 1)}
    months = [0] * 12
    peak_cats = {c: 0 for c in range(0, 6)}
    near, featured, n_modern = [], {}, 0

    for s in storms:
        trop = [p for p in s["pts"] if p["status"] in TROPICAL]
        if not trop:
            continue
        peak = max(p["wind"] for p in trop)
        c = cat(peak)
        y = years[s["year"]]
        if c >= 0:
            y["named"] += 1
        if c >= 1:
            y["hurricanes"] += 1
        if c >= 3:
            y["major"] += 1
        if s["year"] >= MODERN and c >= 0:
            n_modern += 1
            peak_cats[c] += 1
            born = next(p for p in trop if p["wind"] >= 34)
            months[born["date"].month - 1] += 1

        # closest approach to Boca Raton, interpolating between 6-hourly fixes
        best = None
        for a, b in zip(trop, trop[1:] + [None]):
            steps = 1 if b is None else 12
            for k in range(steps):
                t = k / steps
                lat = a["lat"] if b is None else a["lat"] + (b["lat"] - a["lat"]) * t
                lon = a["lon"] if b is None else a["lon"] + (b["lon"] - a["lon"]) * t
                w = a["wind"] if b is None else a["wind"] + (b["wind"] - a["wind"]) * t
                d = miles((lat, lon), BOCA)
                if best is None or d < best[0]:
                    best = (d, w)
        if best and best[0] <= NEAR_MILES and cat(best[1]) >= 0 and s["year"] >= 1900:
            near.append({
                "name": s["name"], "year": s["year"], "miles": round(best[0]),
                "windMph": kt_to_mph(round(best[1])), "cat": cat(round(best[1])),
                "track": [[round(p["lat"], 1), round(p["lon"], 1)] for p in trop],
            })

        key = (s["name"].upper(), s["year"])
        if key in FEATURED:
            featured[f'{s["name"]} {s["year"]}'] = {
                "name": s["name"], "year": s["year"],
                "peakMph": kt_to_mph(peak), "peakCat": c,
                "minPres": min((p["pres"] for p in s["pts"] if p["pres"] > 0), default=None),
                "landfalls": len([p for p in s["pts"] if p["rec"] == "L"]),
                "points": [{
                    "t": f'{p["date"].isoformat()}T{p["hour"]:02d}:00Z',
                    "lat": p["lat"], "lon": p["lon"], "windMph": kt_to_mph(p["wind"]),
                    "pres": p["pres"] if p["pres"] > 0 else None, "status": p["status"],
                    "landfall": p["rec"] == "L",
                } for p in s["pts"]],
            }

    missing = [f"{n.title()} {y}" for n, y in FEATURED if f"{n.title()} {y}" not in featured]
    if missing:
        raise SystemExit(f"featured storms not found: {missing}")

    modern_years = [y for y in years if y >= MODERN]
    out = {
        "source": "NHC HURDAT2 Atlantic best track",
        "sourceFile": os.path.basename(SRC),
        "firstYear": first_year, "lastYear": last_year, "modernFrom": MODERN,
        "years": [{"year": y, **years[y]} for y in modern_years],
        "avg": {k: round(sum(years[y][k] for y in modern_years) / len(modern_years), 1)
                for k in ("named", "hurricanes", "major")},
        "formationByMonth": months,
        "peakCategory": [peak_cats[c] for c in range(6)],
        "modernStorms": n_modern,
        "nearBoca": {"miles": NEAR_MILES, "since": 1900,
                     "storms": sorted(near, key=lambda s: (s["year"], s["name"]))},
        "featured": [featured[f"{n.title()} {y}"] for n, y in FEATURED],
    }
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB)")
    print("avg per year since", MODERN, out["avg"])
    print("by month", months)
    print("peak cats TS..C5", out["peakCategory"])
    nb = out["nearBoca"]["storms"]
    print("near Boca:", len(nb), "named storms;", sum(s["cat"] >= 1 for s in nb), "at hurricane strength;",
          sum(s["cat"] >= 3 for s in nb), "major")
    for f_ in out["featured"]:
        print(f'  {f_["name"]} {f_["year"]}: peak {f_["peakMph"]} mph Cat{f_["peakCat"]}, {f_["minPres"]} mb, {len(f_["points"])} pts')
    print("last 3 years:", out["years"][-3:])


if __name__ == "__main__":
    main()
