#!/usr/bin/env python3
"""Skywatch — xbar (https://xbarapp.com) menu bar plugin.

Setup:
  1. Install xbar (brew install --cask xbar), launch once to pick a plugins folder.
  2. Edit DATA_URL below to your published data.json URL.
  3. Copy this file into the xbar plugins folder, keep the ".15m.py" suffix
     (that's the refresh interval — every 15 minutes) and make it executable:
       chmod +x skywatch.15m.py
  4. Refresh xbar (click the menu bar icon -> Refresh All).

xbar format: first line (before the first "---") is what shows in the menu
bar itself; everything after "---" is the dropdown.
"""
import json
import urllib.request

DATA_URL = "https://YOUR_USERNAME.github.io/skywatch/data.json"


def main():
    try:
        with urllib.request.urlopen(DATA_URL, timeout=10) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print("Skywatch: error")
        print("---")
        print(f"Couldn't load data.json: {e}")
        return

    nights = sorted(data["nights"], key=lambda n: n["score"], reverse=True)
    best = nights[0]

    symbol = "\U0001F31F" if best["score"] >= 65 else ("\u26A0\uFE0F" if best["score"] >= 35 else "\u2601\uFE0F")
    print(f"{symbol} {best['score']} {best['night_of']}")
    print("---")
    print(f"{data['location']['name']} | color=#8993ad")
    print("---")

    for n in nights:
        print(f"{n['night_of']} — score {n['score']}")
        print(f"--cloud {round(n.get('cloud_cover_avg', 0))}% · dew {n.get('dew_risk')} · moon {round(n.get('moon_illumination_pct', 0))}% | size=11 color=#8993ad")
        print(f"--best: {n.get('best_target') or '—'} | size=11")
        top_targets = sorted(n["targets"], key=lambda t: t["hours_above_30deg"], reverse=True)[:3]
        for t in top_targets:
            gear = t.get("gear", {})
            setting = f" @ {gear.get('optic_setting')}" if gear.get("optic_setting") else ""
            print(f"--  {t['target']}: {t['hours_above_30deg']}h above 30°, moon {t['moon_interference']} | size=10 color=#8993ad")
            print(f"--    {gear.get('recommended_optic', '?')}{setting} · {gear.get('suggested_sub_length_s', '?')}s subs | size=9 color=#5fd0c7")


if __name__ == "__main__":
    main()
