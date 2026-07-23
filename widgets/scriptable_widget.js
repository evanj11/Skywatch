// Skywatch — iOS home screen widget (Scriptable app)
// Setup:
//   1. Install "Scriptable" from the App Store (free).
//   2. Create a new script in Scriptable, paste this in, rename it "Skywatch".
//   3. Replace DATA_URL below with your published data.json URL
//      (e.g. https://<you>.github.io/skywatch/data.json).
//   4. Long-press your home screen -> Add Widget -> Scriptable -> pick this
//      script -> choose "small" or "medium".

const DATA_URL = "https://YOUR_USERNAME.github.io/skywatch/data.json";

async function run() {
  const widget = new ListWidget();
  widget.backgroundColor = new Color("#0a0e17");

  try {
    const req = new Request(DATA_URL);
    const data = await req.loadJSON();
    const best = data.nights.reduce((a, b) => (b.score > a.score ? b : a));

    const title = widget.addText("SKYWATCH");
    title.font = Font.mediumSystemFont(11);
    title.textColor = new Color("#8993ad");
    widget.addSpacer(6);

    const dateText = widget.addText(best.night_of);
    dateText.font = Font.boldSystemFont(16);
    dateText.textColor = new Color("#dfe6f5");

    widget.addSpacer(4);
    const scoreText = widget.addText(`Score ${best.score}`);
    scoreText.font = Font.systemFont(13);
    scoreText.textColor = best.score >= 65 ? new Color("#5fd0c7")
                        : best.score >= 35 ? new Color("#e0a458")
                        : new Color("#d9686b");

    widget.addSpacer(6);
    const targetText = widget.addText(best.best_target || "—");
    targetText.font = Font.systemFont(12);
    targetText.textColor = new Color("#dfe6f5");
    targetText.lineLimit = 2;

    widget.addSpacer(4);
    const metaText = widget.addText(
      `cloud ${Math.round(best.cloud_cover_avg)}% · dew ${best.dew_risk} · moon ${Math.round(best.moon_illumination_pct)}%`
    );
    metaText.font = Font.systemFont(9);
    metaText.textColor = new Color("#8993ad");
    metaText.lineLimit = 2;

    const bestTargetDetail = (best.targets || []).find(t => t.target === best.best_target);
    if (bestTargetDetail && bestTargetDetail.gear) {
      const g = bestTargetDetail.gear;
      widget.addSpacer(3);
      const gearText = widget.addText(
        `${g.recommended_optic}${g.optic_setting ? " @ " + g.optic_setting : ""} · ${g.suggested_sub_length_s}s`
      );
      gearText.font = Font.systemFont(9);
      gearText.textColor = new Color("#5fd0c7");
      gearText.lineLimit = 2;
    }

  } catch (e) {
    const errText = widget.addText("Couldn't load data");
    errText.font = Font.systemFont(12);
    errText.textColor = new Color("#d9686b");
  }

  return widget;
}

const widget = await run();
if (config.runsInWidget) {
  Script.setWidget(widget);
} else {
  widget.presentSmall();
}
Script.complete();
