"""Composite 0-100 'how good is this night' score, plus a best-target pick."""


def score_night(night: dict, target_visibilities: list[dict]) -> dict:
    cloud = night.get("cloud_cover_avg", 100.0)
    precip = night.get("precipitation_probability_avg", 100.0)
    dew_penalty = {"low": 0, "moderate": 10, "high": 25}.get(night.get("dew_risk"), 15)
    moon_illum = night.get("moon_illumination_pct", 100.0)

    # Start at 100, subtract penalties. Cloud cover matters most.
    score = 100.0
    score -= cloud * 0.6
    score -= precip * 0.3
    score -= dew_penalty
    score -= moon_illum * 0.15
    score = max(0.0, min(100.0, score))

    # Best target: in-season, low moon interference, most hours above threshold.
    candidates = [t for t in target_visibilities if t["in_season"]]
    candidates.sort(
        key=lambda t: (
            {"none": 0, "low": 1, "moderate": 2, "high": 3}[t["moon_interference"]],
            -t["hours_above_30deg"],
        )
    )
    best_target = candidates[0]["target"] if candidates else None

    return {
        "night_of": night["night_of"],
        "score": round(score, 1),
        "cloud_cover_avg": cloud,
        "dew_risk": night.get("dew_risk"),
        "moon_illumination_pct": moon_illum,
        "best_target": best_target,
        "targets": target_visibilities,
    }
