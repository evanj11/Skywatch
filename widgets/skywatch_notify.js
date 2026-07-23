// Skywatch — evening notification (Scriptable app)
// Fires a local notification listing tonight's top 3 targets + a gear
// suggestion for each. Meant to be triggered daily at ~5pm by a Shortcuts
// Personal Automation (see README for setup) — running it directly in
// Scriptable also works, for testing.
//
// Setup:
//   1. Same as the widget script: install Scriptable, create a new script,
//      paste this in, name it "Skywatch Notify".
//   2. Replace DATA_URL below with your published data.json URL.
//   3. Test with the ▶ button — you should get a notification within a
//      few seconds.
//   4. Set up the daily trigger in the Shortcuts app (see README).

const DATA_URL = "https://YOUR_USERNAME.github.io/skywatch/data.json";
const TOP_N = 3;

function todayLocalISO() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function rankTargets(targets) {
  const interferenceRank = { none: 0, low: 1, moderate: 2, high: 3 };
  return [...targets]
    .filter(t => t.in_season)
    .sort((a, b) => {
      const ai = interferenceRank[a.moon_interference] ?? 9;
      const bi = interferenceRank[b.moon_interference] ?? 9;
      if (ai !== bi) return ai - bi;
      return b.hours_above_30deg - a.hours_above_30deg;
    })
    .slice(0, TOP_N);
}

function formatTargetLine(t) {
  const gear = t.gear || {};
  const settingStr = gear.optic_setting ? ` @ ${gear.optic_setting}` : "";
  return (
    `• ${t.target} — ${t.hours_above_30deg}h up, moon ${t.moon_interference}\n` +
    `   ${gear.recommended_optic || "?"}${settingStr}, ${gear.suggested_sub_length_s || "?"}s subs`
  );
}

async function main() {
  const n = new Notification();

  try {
    const req = new Request(DATA_URL);
    const data = await req.loadJSON();

    const todayStr = todayLocalISO();
    let night = data.nights.find(x => x.night_of === todayStr);

    if (!night) {
      // Fall back to the closest upcoming night if today isn't in the window
      // (e.g. the backend hasn't refreshed yet, or clocks are slightly off).
      night = data.nights
        .filter(x => x.night_of >= todayStr)
        .sort((a, b) => (a.night_of < b.night_of ? -1 : 1))[0];
    }

    if (!night) {
      n.title = "Skywatch";
      n.body = "No forecast data available for tonight.";
    } else {
      const top = rankTargets(night.targets);
      n.title = `Skywatch — Tonight (score ${night.score})`;
      n.subtitle = `${data.location.name} · cloud ${Math.round(night.cloud_cover_avg)}% · dew ${night.dew_risk} · moon ${Math.round(night.moon_illumination_pct)}%`;
      n.body = top.length
        ? top.map(formatTargetLine).join("\n")
        : "Nothing in your watchlist clears 30° tonight.";
    }
  } catch (e) {
    n.title = "Skywatch — error";
    n.body = `Couldn't load data: ${e.message}`;
  }

  n.sound = "default";
  await n.schedule();
}

await main();
Script.complete();
