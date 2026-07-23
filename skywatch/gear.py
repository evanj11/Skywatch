"""Gear-aware per-target recommendations: which optic to use, how it'll frame
the target, a starting sub-length, and a filter/moon note.

All gear specs live in gear.json (repo root) — this module only reads that
file and does the math. Swap in new telescopes/cameras/filters by editing
gear.json; nothing here needs to change unless the *kind* of recommendation
logic itself needs to change.

This is a heuristic starting point, not a precisely modeled imaging-planning
tool — framing fit and sub-length are rules of thumb, not SNR calculations.
"""
import json
import math
from pathlib import Path

# Ideal fraction of the frame width a target should occupy for pleasing framing.
IDEAL_FILL_FRACTION = 0.35
# Acceptable range around that before we call the fit "poor".
GOOD_FIT_RANGE = (0.10, 0.85)


def load_gear(path: str = "gear.json") -> dict:
    with open(path) as f:
        return json.load(f)


def _fov_deg(focal_length_mm: float, sensor_dim_mm: float) -> float:
    """Angular field of view (degrees) for one sensor dimension at a given focal length."""
    return 2 * math.degrees(math.atan(sensor_dim_mm / (2 * focal_length_mm)))


def _fit_ratio(target_size_arcmin: float, fov_width_deg: float) -> float:
    target_size_deg = target_size_arcmin / 60.0
    return target_size_deg / fov_width_deg


def _fit_label(ratio: float) -> str:
    lo, hi = GOOD_FIT_RANGE
    if ratio < lo:
        return "small in frame — more focal length would fill it out better"
    if ratio > hi:
        return "won't fit in frame — use less focal length, or plan a mosaic"
    return "good framing fit"


def _best_focal_length_for_target(target_size_arcmin: float, sensor_width_mm: float,
                                    fl_min: float, fl_max: float) -> float:
    """For a zoom lens: the focal length within [fl_min, fl_max] that frames
    the target closest to IDEAL_FILL_FRACTION of the width."""
    target_size_deg = target_size_arcmin / 60.0
    desired_fov_deg = target_size_deg / IDEAL_FILL_FRACTION
    # invert the FOV formula: fov = 2*atan(sensor/(2*fl))  =>  fl = sensor/(2*tan(fov/2))
    ideal_fl = sensor_width_mm / (2 * math.tan(math.radians(desired_fov_deg / 2)))
    return max(fl_min, min(fl_max, ideal_fl))


def recommend_optic(target: dict, gear: dict) -> dict:
    """Pick the best optic (and, for the zoom, the best focal length setting)
    for one target, based purely on framing fit."""
    camera = gear["camera"]
    sensor_w = camera["sensor_width_mm"]
    target_size = target.get("size_arcmin", 20.0)

    candidates = []
    for optic in gear["optics"]:
        if optic["type"] == "zoom_lens":
            fl = _best_focal_length_for_target(
                target_size, sensor_w, optic["focal_length_min_mm"], optic["focal_length_max_mm"]
            )
            fov_w = _fov_deg(fl, sensor_w)
            ratio = _fit_ratio(target_size, fov_w)
            candidates.append({
                "optic": optic["name"],
                "setting": f"{round(fl)}mm",
                "fov_width_deg": round(fov_w, 2),
                "fit_ratio": ratio,
                "fit_label": _fit_label(ratio),
            })
        else:
            fl = optic["focal_length_mm"]
            fov_w = _fov_deg(fl, sensor_w)
            ratio = _fit_ratio(target_size, fov_w)
            candidates.append({
                "optic": optic["name"],
                "setting": None,
                "fov_width_deg": round(fov_w, 2),
                "fit_ratio": ratio,
                "fit_label": _fit_label(ratio),
            })

    # Best = closest fit_ratio to the ideal fill fraction.
    best = min(candidates, key=lambda c: abs(c["fit_ratio"] - IDEAL_FILL_FRACTION))
    return best


def suggested_sub_length_s(gear: dict, guiding: bool) -> int:
    mount = gear["mount"]
    return mount["guided_max_sub_s"] if guiding else mount["unguided_max_sub_s"]


def filter_note(target: dict, night: dict, gear: dict) -> str:
    """A plain-language note about filters given what you own (or don't) and
    tonight's moon conditions."""
    filters = gear.get("filters", [])
    moon_pct = night.get("moon_illumination_pct", 0)
    interference = target.get("moon_interference", "none")
    modified = gear.get("camera", {}).get("modified", False)

    notes = []

    if not filters:
        if interference in ("moderate", "high"):
            notes.append(
                f"No filters yet, and moon interference is {interference} ({moon_pct}% illuminated) — "
                "a broadband/galaxy or bright-cluster target will hold up better tonight than a faint nebula."
            )
        if target.get("ha_dominant") and not modified:
            notes.append(
                "This target is H-alpha dominant and your a7III is unmodified, so it'll come in dimmer "
                "than broadband targets of similar listed brightness — expect to need more total integration time, "
                "or treat this as a lower-priority target until you have a narrowband/dual-band filter or a mod."
            )
    else:
        # Basic placeholder for once filters exist — refine as you actually add some.
        notes.append(f"Owned filters: {', '.join(f['name'] for f in filters)} — pick based on tonight's target/moon.")

    return " ".join(notes) if notes else "No filter concerns for this target tonight."


def gear_recommendation(target: dict, night: dict, gear: dict, guiding: bool = True) -> dict:
    """Full recommendation bundle for one target on one night."""
    optic = recommend_optic(target, gear)
    return {
        "recommended_optic": optic["optic"],
        "optic_setting": optic["setting"],
        "fov_width_deg": optic["fov_width_deg"],
        "framing": optic["fit_label"],
        "suggested_sub_length_s": suggested_sub_length_s(gear, guiding),
        "guiding_assumed": guiding,
        "filter_note": filter_note(target, night, gear),
    }
