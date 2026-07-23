#!/usr/bin/env python3
"""Entry point: resolve location -> fetch weather -> build nightly + target
reports -> attach gear recommendations -> score each night -> write
site/data.json for the webpage, Scriptable widget/notification, and xbar
plugin to consume.

Usage:
    GEONAMES_USERNAME=yourname python build.py "Norman, OK" --nights 7
    python build.py "Broomfield, CO" --gear gear.json --no-guiding
"""
import argparse
import json
import os
from datetime import datetime, timezone

from skywatch.location import resolve_location
from skywatch.weather import fetch_hourly_weather
from skywatch.night import build_observer, nightly_reports
from skywatch.targets import DEFAULT_WATCHLIST, target_visibility
from skywatch.score import score_night
from skywatch.gear import load_gear, gear_recommendation


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("location", help='e.g. "Broomfield, CO"')
    parser.add_argument("--nights", type=int, default=7)
    parser.add_argument("--out", default="site/data.json")
    parser.add_argument("--gear", default="gear.json", help="path to gear config")
    parser.add_argument("--no-guiding", action="store_true",
                         help="assume unguided subs instead of ASIAIR-guided")
    args = parser.parse_args()

    gear = load_gear(args.gear)
    guiding = not args.no_guiding

    loc = resolve_location(args.location)
    # +2 days buffer: the last night's dark window runs into the following
    # morning, and UTC-date rollover can push that past a `nights`-sized window.
    weather_df = fetch_hourly_weather(loc, forecast_days=args.nights + 2)
    observer = build_observer(loc, weather_df.iloc[0])
    nights = nightly_reports(observer, weather_df, n_nights=args.nights)

    scored_nights = []
    for night in nights:
        visibilities = [
            target_visibility(
                t, observer, night["dark_window_start_utc"], night["dark_window_end_utc"]
            )
            for t in DEFAULT_WATCHLIST
        ]
        for v in visibilities:
            v["gear"] = gear_recommendation(v, night, gear, guiding=guiding)
        scored_nights.append(score_night(night, visibilities))

    scored_nights.sort(key=lambda n: n["score"], reverse=True)

    output = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "location": loc,
        "gear_profile": {
            "camera": gear["camera"]["name"],
            "modified": gear["camera"]["modified"],
            "optics": [o["name"] for o in gear["optics"]],
            "filters": [f["name"] for f in gear.get("filters", [])],
            "guiding_assumed": guiding,
        },
        "best_night": scored_nights[0]["night_of"] if scored_nights else None,
        "nights": scored_nights,
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(output, f, indent=2)

    print(f"Wrote {args.out}")
    print(f"Best night: {output['best_night']} (score {scored_nights[0]['score']})")


if __name__ == "__main__":
    main()
