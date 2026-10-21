#!/usr/bin/env python3
"""Turn mapping-audit/results.json into the honest per-skin summary table used in the
final audit report. Read-only; prints to stdout."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CONTROLS = ["playpause", "prev", "next", "repeat", "queue", "vol", "seek", "shuffle", "visualizer", "album_art"]

results = json.load(open(os.path.join(HERE, "results.json")))

rows = []
for skin, r in results.items():
    if "error" in r:
        rows.append((skin, None, None, None, "ERROR: " + r["error"]))
        continue
    parsed = r["parsed"]
    ctrls = parsed["controls"]
    counts = {"CORRECT": 0, "WRONG-LOCATION": 0, "WRONG-CONTROL": 0, "MISSED": 0}
    for cid in CONTROLS:
        v = ctrls.get(cid, {}).get("verdict", "MISSED")
        counts[v] = counts.get(v, 0) + 1
    rows.append((skin, r["templated"], parsed["mapping_score_0_10"], counts, parsed["summary"]))

print(f"{'skin':<18}{'mode':<13}{'score':<7}{'C':<4}{'WL':<4}{'WC':<4}{'M':<4}summary")
for skin, templated, score, counts, summary in sorted(rows, key=lambda x: -(x[2] or 0)):
    mode = "n/a" if templated is None else ("templated" if templated else "templateless")
    if counts is None:
        print(f"{skin:<18}{mode:<13}{'—':<7}{summary}")
        continue
    print(f"{skin:<18}{mode:<13}{score:<7}{counts['CORRECT']:<4}{counts['WRONG-LOCATION']:<4}{counts['WRONG-CONTROL']:<4}{counts['MISSED']:<4}{summary}")
