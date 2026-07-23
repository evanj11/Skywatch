# Skywatch

A nightly imaging-conditions + target-visibility report, published as a static
JSON file + webpage, with a home-screen widget (iOS) and menu-bar plugin
(macOS) that both read from the same data.

## How it fits together

```
build.py  →  site/data.json  →  site/index.html   (bookmark/add-to-home-screen)
                              →  scriptable_widget.js  (iOS home screen widget)
                              →  skywatch.15m.py        (macOS menu bar, via xbar)
```

`build.py` is the only thing that does real work: resolves your location,
pulls a 7-day hourly forecast, computes twilight/moon/dew info per night, and
scores each night's visibility for a watchlist of targets (see
`skywatch/targets.py` — edit `DEFAULT_WATCHLIST` to match what you actually
shoot). Everything else just reads the JSON it produces.

## One-time setup

1. **Geonames account** (free, for location lookup): sign up at
   https://www.geonames.org/login, then enable the free web service under
   your account settings.

2. **Repo + GitHub Pages**
   - Push this project to a new GitHub repo.
   - In the repo: Settings → Pages → Source → "GitHub Actions".
   - In the repo: Settings → Secrets and variables → Actions:
     - Add secret `GEONAMES_USERNAME` = your geonames username.
     - Add variable `SKYWATCH_LOCATION` = e.g. `Norman, OK`.
   - The workflow in `.github/workflows/build.yml` runs on a schedule
     (default: twice a day) and publishes `site/` to Pages. You can also
     trigger it manually from the Actions tab.
   - Your data will be live at
     `https://<your-username>.github.io/<repo-name>/data.json` and the page
     at `https://<your-username>.github.io/<repo-name>/`.

3. **Webpage on your phone**: open the Pages URL in Safari/Chrome, then
   "Add to Home Screen" — it'll behave like an app icon, loads instantly.

4. **iOS widget**: install the free Scriptable app, create a new script,
   paste in `widgets/scriptable_widget.js`, update `DATA_URL` at the top to
   your `data.json` URL, then add a Scriptable widget to your home screen and
   pick this script.

5. **macOS menu bar**: install xbar (`brew install --cask xbar`), copy
   `widgets/skywatch.15m.py` into your xbar plugins folder, update `DATA_URL`
   at the top, `chmod +x` it, and refresh xbar.

6. **Evening notification (top 3 targets at 5pm)**:
   - In Scriptable, create another new script, paste in
     `widgets/skywatch_notify.js`, name it "Skywatch Notify", and update
     `DATA_URL` the same way.
   - Test it with the ▶ button — you should get a notification within a
     few seconds listing tonight's top 3 targets and a gear suggestion for
     each.
   - Open the **Shortcuts** app → **Automation** tab → **+** → **Create
     Personal Automation** → **Time of Day** → set it to 5:00 PM, repeat
     Daily → **Next** → **Add Action** → search "Script" → choose
     **Run Script** (this is Scriptable's action) → tap the script name and
     pick **Skywatch Notify** → **Next** → turn **Ask Before Running** OFF
     → **Done**.
   - The first time it fires, iOS will ask for notification permission —
     allow it.

## Updating your gear

Everything gear-related lives in `gear.json` at the repo root — camera
sensor size, your optics (telescope/lenses with focal lengths), filters you
own, and mount/guiding capability. When you get a new telescope, sell a
lens, or buy a filter, **edit `gear.json` only** — no code changes needed.
The next scheduled run (or a manual "Run workflow" in the Actions tab) picks
it up automatically and recalculates framing/exposure/filter suggestions for
every target.

A few things worth knowing when editing it:
- `optics` entries are either `"type": "telescope"` / `"prime_lens"` (fixed
  `focal_length_mm`) or `"type": "zoom_lens"` (give `focal_length_min_mm` /
  `focal_length_max_mm` instead — the code picks the best focal length within
  that range per target).
- `camera.modified: true/false` matters for H-alpha-dominant targets (like
  emission nebulae) — an unmodified camera gets a specific note about reduced
  sensitivity to those.
- `mount.guided_max_sub_s` / `unguided_max_sub_s` drive the suggested sub
  length; `build.py --no-guiding` switches the whole run to the unguided
  number (e.g. for a night you don't want to bother setting up the ASIAIR).
- `filters: []` (empty) triggers moon-aware notes suggesting when a
  broadband/bright target would hold up better than a faint one; once you
  add filters here, extend `filter_note()` in `skywatch/gear.py` to give
  per-filter guidance instead of the generic placeholder.

## Running locally (for testing/tweaking)

```bash
pip install -r requirements.txt
export GEONAMES_USERNAME=yourname
python build.py "Broomfield, CO" --nights 7
```

Writes `site/data.json`. Open `site/index.html` in a browser (or run
`python -m http.server` from inside `site/`) to preview.

## Extending

- **Targets**: edit `DEFAULT_WATCHLIST` in `skywatch/targets.py`. RA/Dec in
  degrees — easy to pull from SIMBAD, Stellarium, or a Telescopius export.
  `size_arcmin` (approx. major axis) drives the gear framing-fit logic, and
  `ha_dominant` flags targets where an unmodified camera underperforms.
- **Gear**: see "Updating your gear" above — edit `gear.json`, not code.
- **Scoring weights**: `skywatch/score.py` — currently weights cloud cover
  heaviest, then precipitation chance, dew risk, and moon illumination.
- **Bortle/light-pollution context**: not wired in yet — see
  `imaging_night_planner_spec.md` section 2.5 for the plan.
- **Session logbook**: also not wired in yet — section 2.6/2.7 of the spec.
  This is also what would eventually let the gear/filter recommendations get
  calibrated against your actual results instead of the current heuristics.
