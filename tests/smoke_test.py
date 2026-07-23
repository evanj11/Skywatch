"""Offline smoke test — uses synthetic weather data so it runs without any
network access (no geonames/open-meteo calls), just to validate the
astropy/astroplan pipeline logic end to end.

Run: python tests/smoke_test.py
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import pandas as pd
from skywatch.night import build_observer, nightly_reports
from skywatch.targets import DEFAULT_WATCHLIST, target_visibility
from skywatch.score import score_night
from skywatch.gear import load_gear, gear_recommendation

LOCATION = {
    "name": "Norman, OK",
    "latitude": 35.22257,
    "longitude": -97.43948,
    "timezone": "America/Chicago",
    "elevation_m": 357.0,
}


def synthetic_weather(hours=216):  # 7 nights + 2 days of padding
    dates = pd.date_range("2026-07-23", periods=hours, freq="h", tz="UTC")
    rng = np.random.default_rng(42)
    return pd.DataFrame({
        "date": dates,
        "temperature_2m": rng.uniform(15, 30, hours),
        "cloud_cover": rng.uniform(0, 60, hours),
        "cloud_cover_low": rng.uniform(0, 30, hours),
        "cloud_cover_high": rng.uniform(0, 30, hours),
        "dew_point_2m": rng.uniform(10, 22, hours),
        "surface_pressure": rng.uniform(970, 980, hours),
        "visibility": rng.uniform(10000, 30000, hours),
        "precipitation_probability": rng.uniform(0, 20, hours),
        "relative_humidity_2m": rng.uniform(40, 90, hours),
        "is_day": np.tile([1] * 12 + [0] * 12, hours // 24 + 1)[:hours],
    })


def main():
    gear = load_gear(os.path.join(os.path.dirname(__file__), "..", "gear.json"))
    weather_df = synthetic_weather()
    observer = build_observer(LOCATION, weather_df.iloc[0])
    nights = nightly_reports(observer, weather_df, n_nights=7)
    assert len(nights) == 7

    for night in nights:
        visibilities = [
            target_visibility(t, observer, night["dark_window_start_utc"], night["dark_window_end_utc"])
            for t in DEFAULT_WATCHLIST
        ]
        for v in visibilities:
            v["gear"] = gear_recommendation(v, night, gear, guiding=True)
            assert "recommended_optic" in v["gear"]
        scored = score_night(night, visibilities)
        print(f"{scored['night_of']}: score={scored['score']:>5} best={scored['best_target']}")

    print("\nSmoke test passed (including gear recommendations).")


if __name__ == "__main__":
    main()
