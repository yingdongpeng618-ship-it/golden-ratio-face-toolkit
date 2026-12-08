#!/usr/bin/env python3
"""
golden_ratio_face.py - dependency-free implementation of three facial proportion
checks against phi (1.618), matching the definitions documented in docs/formulas.md.

Two input modes:

  1) distances  - you supply three pairs of straight-line distances
                  (face length / face width, mouth width / nose width,
                   lip-centre-to-chin / lip-centre-to-nose-base)

  2) points     - you supply 2D pixel coordinates for the landmark indices listed
                  in data/landmark-indices.csv; distances are then computed as
                  straight lines in the image plane

Run:
  python3 golden_ratio_face.py --example
  python3 golden_ratio_face.py --input examples/distances.json
  python3 golden_ratio_face.py --input examples/synthetic_points.json --mode points

Output: a human readable table on stdout, plus a JSON summary.

This is a proportions calculator. It is not a beauty rating, not a population
percentile and not a measurement-accuracy estimate.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Dict, List, Optional, Tuple

PHI = 1.618          # fixed comparison value, also called the golden ratio
PENALTY = 250        # score multiplier: a design choice of the reference tool
HAIRLINE_FACTOR = 1.15  # fallback slope used when no hairline boundary is found

# Landmark indices used by the reference implementation.
# (index -> short role description; see data/landmark-indices.csv)
IDX_CHIN = 152
IDX_CHEEK_LEFT = 234
IDX_CHEEK_RIGHT = 454
IDX_MOUTH_LEFT = 61
IDX_MOUTH_RIGHT = 291
IDX_NOSE_WING_LEFT = 98
IDX_NOSE_WING_RIGHT = 327
IDX_LIP_UPPER = 13
IDX_LIP_LOWER = 14
IDX_NOSE_BASE = 2
IDX_MESH_TOP = 10

Point = Tuple[float, float]


def dist(a: Point, b: Point) -> float:
    """Straight-line distance in 2D."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def midpoint(a: Point, b: Point) -> Point:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def hairline_fallback(chin: Point, mesh_top: Point) -> Point:
    """
    Heuristic used when hair segmentation finds no boundary above the forehead:

        H = chin + 1.15 * (mesh_top - chin)

    This is a specified heuristic, not a measured hairline and not a
    scientific calibration. Points in the image plane, y growing downwards.
    """
    return (
        chin[0] + HAIRLINE_FACTOR * (mesh_top[0] - chin[0]),
        chin[1] + HAIRLINE_FACTOR * (mesh_top[1] - chin[1]),
    )


def component(numerator: float, denominator: float) -> Dict[str, object]:
    """
    One ratio vs phi.

        ratio    = numerator / denominator
        distance = |ratio - phi| / phi
        score    = round(max(0, 100 - 250 * distance))
    """
    ratio = numerator / denominator
    distance = abs(ratio - PHI) / PHI
    score = round(max(0.0, 100.0 - PENALTY * distance))
    return {
        "ratio": round(ratio, 4),
        "distance_pct": round(distance * 100, 2),
        "score": score,
    }


def from_points(points: Dict[str, Point], hairline: Optional[Point] = None) -> Dict[str, object]:
    """Build the three pairs from landmark coordinates (pixel space)."""
    chin = points["chin"]
    cheek_l = points["cheek_left"]
    cheek_r = points["cheek_right"]
    mouth_l = points["mouth_left"]
    mouth_r = points["mouth_right"]
    wing_l = points["nose_wing_left"]
    wing_r = points["nose_wing_right"]
    lip_center = midpoint(points["lip_upper"], points["lip_lower"])
    nose_base = points["nose_base"]

    h = hairline
    hairline_source = "supplied"
    if h is None:
        h = hairline_fallback(chin, points["mesh_top"])
        hairline_source = f"fallback: chin + {HAIRLINE_FACTOR} * (mesh_top - chin)"

    face_length = dist(h, chin)
    face_width = dist(cheek_l, cheek_r)
    mouth_width = dist(mouth_l, mouth_r)
    nose_width = dist(wing_l, wing_r)
    lip_to_chin = dist(lip_center, chin)
    lip_to_nose = dist(lip_center, nose_base)

    result = from_distances(
        face_length=face_length,
        face_width=face_width,
        mouth_width=mouth_width,
        nose_width=nose_width,
        lip_to_chin=lip_to_chin,
        lip_to_nose_base=lip_to_nose,
    )
    result["hairline"] = {
        "point": [round(h[0], 2), round(h[1], 2)],
        "source": hairline_source,
    }
    result["distances_px"] = {
        "face_length": round(face_length, 2),
        "face_width": round(face_width, 2),
        "mouth_width": round(mouth_width, 2),
        "nose_width": round(nose_width, 2),
        "lip_to_chin": round(lip_to_chin, 2),
        "lip_to_nose_base": round(lip_to_nose, 2),
    }
    return result


def from_distances(
    face_length: Optional[float] = None,
    face_width: Optional[float] = None,
    mouth_width: Optional[float] = None,
    nose_width: Optional[float] = None,
    lip_to_chin: Optional[float] = None,
    lip_to_nose_base: Optional[float] = None,
) -> Dict[str, object]:
    """
    Build the three pairs from scalar distances. Any pair needs both members in
    one consistent unit. Missing pairs are reported by name, never filled in.
    """
    pairs = [
        ("R1 face length / face width", face_length, face_width),
        ("R2 mouth width / nose width", mouth_width, nose_width),
        ("R3 lip centre to chin / lip centre to nose base", lip_to_chin, lip_to_nose_base),
    ]
    parts: List[Dict[str, object]] = []
    missing: List[str] = []
    for name, num, den in pairs:
        if num is None or den is None or den == 0:
            missing.append(name)
            continue
        row = component(float(num), float(den))
        row["name"] = name
        parts.append(row)

    scores = [p["score"] for p in parts]
    complete = round(sum(scores) / len(scores)) if len(scores) == 3 else None
    return {
        "phi": PHI,
        "penalty_multiplier": PENALTY,
        "components": parts,
        "missing_components": missing,
        "complete_score": complete,
        "complete_available": complete is not None,
    }


def load_points(payload: Dict[str, object]) -> Dict[str, Point]:
    """Accept {name: [x, y]} or {"landmarks": {index: [x, y]}} and normalise."""
    named = {
        "chin": IDX_CHIN,
        "cheek_left": IDX_CHEEK_LEFT,
        "cheek_right": IDX_CHEEK_RIGHT,
        "mouth_left": IDX_MOUTH_LEFT,
        "mouth_right": IDX_MOUTH_RIGHT,
        "nose_wing_left": IDX_NOSE_WING_LEFT,
        "nose_wing_right": IDX_NOSE_WING_RIGHT,
        "lip_upper": IDX_LIP_UPPER,
        "lip_lower": IDX_LIP_LOWER,
        "nose_base": IDX_NOSE_BASE,
        "mesh_top": IDX_MESH_TOP,
    }
    raw = payload.get("landmarks", payload)
    out: Dict[str, Point] = {}
    for name, idx in named.items():
        if name in raw:
            x, y = raw[name]
            out[name] = (float(x), float(y))
        elif str(idx) in raw:
            x, y = raw[str(idx)]  # type: ignore[index]
            out[name] = (float(x), float(y))
        else:
            raise SystemExit(f"missing landmark: {name} (index {idx})")
    return out


def print_table(res: Dict[str, object]) -> None:
    print(f"phi = {res['phi']}    score multiplier = {res['penalty_multiplier']}")
    print("-" * 72)
    print(f"{'component':<46}{'ratio':>8}{'dist%':>8}{'score':>7}")
    for c in res["components"]:  # type: ignore[union-attr]
        print(f"{c['name']:<46}{c['ratio']:>8}{c['distance_pct']:>8}{c['score']:>7}")
    for m in res["missing_components"]:  # type: ignore[union-attr]
        print(f"{m:<46}{'-':>8}{'-':>8}{'-':>7}")
    print("-" * 72)
    if res["complete_available"]:
        print(f"complete score (mean of three) = {res['complete_score']}")
    else:
        print("complete score not available: missing " + ", ".join(res["missing_components"]))  # type: ignore[arg-type]


EXAMPLE = {
    "face_length": 20,
    "face_width": 13,
    "mouth_width": 5.2,
    "nose_width": 3.2,
    "lip_to_chin": 3.4,
    "lip_to_nose_base": 2.1,
}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Three facial proportion checks against phi = 1.618")
    ap.add_argument("--input", help="JSON file with distances or landmark coordinates")
    ap.add_argument("--mode", choices=["distances", "points"], default="distances")
    ap.add_argument("--example", action="store_true", help="run the synthetic example in the README")
    ap.add_argument("--json", action="store_true", help="print JSON only")
    args = ap.parse_args(argv)

    if args.example:
        res = from_distances(**EXAMPLE)
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if args.mode == "points":
            pts = load_points(payload)
            hairline = payload.get("hairline")
            res = from_points(pts, (float(hairline[0]), float(hairline[1])) if hairline else None)
        else:
            res = from_distances(
                face_length=payload.get("face_length"),
                face_width=payload.get("face_width"),
                mouth_width=payload.get("mouth_width"),
                nose_width=payload.get("nose_width"),
                lip_to_chin=payload.get("lip_to_chin"),
                lip_to_nose_base=payload.get("lip_to_nose_base"),
            )
    else:
        ap.print_help()
        return 2

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print_table(res)
        print()
        print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
