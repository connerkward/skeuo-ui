#!/usr/bin/env python3
"""Build a human-confirmation sheet from the VLM mapping audit.
Worst-first cards, each with the labeled overlay the VLM judged + per-control
verdicts + my one-line conclusion of the fix. Served for in-browser review."""
import json, pathlib, html

HERE = pathlib.Path(__file__).parent
res = json.loads((HERE / "results.json").read_text())

# My conclusion of the ROOT ISSUE + fix target per skin (author: extraction analysis).
CONCLUSION = {
    "steam-porthole": "Templated, but the paint model rearranged the button cluster, so the template's fixed boxes land one-off across the whole transport row (play→knob, prev→repeat, next→queue, vol→repeat) AND the two screens are swapped. Worst offender. Fix: reconcile template roles to the ACTUAL detected blobs by position, don't paste template coords blindly.",
    "claymation": "Templateless grid drift — the whole button lattice is offset by ~one cell, so prev/next/repeat/queue/vol/shuffle all land on the wrong neighbor or empty space. Only playpause + album_art correct. Fix: transport-button positional re-assignment + isolated vol-knob + seek detection.",
    "wc-goldshield": "Templated cyclic shift-by-one on the button ring (play→prev→next→repeat→queue→shuffle each land on the next control) PLUS album_art ↔ visualizer screens swapped. Fix: same template-vs-detected reconciliation as steam-porthole + screen-role disambiguation.",
    "biomech-giger": "next/repeat swapped (next box on blank, repeat box on the real >>| icon) and seek↔visualizer swapped (the long slot labeled visualizer IS the seek). Vol + everything else correct. Fix: transport pair disambiguation + seek-vs-visualizer slot classification.",
    "fa-sky": "prev/next boxes swapped, and seek MISSED (box sits on visualizer+empty space; the real diagonal seek slot is undetected). Everything else correct. Fix: prev/next order + detect the diagonal seek groove.",
    "wmp-vario": "vol MISSED (box on a speaker element; real knob is the separate bottom asset), repeat on a blank button (no repeat icon painted), album_art box absent. Fix: isolated vol-knob detection + honor that this paint has no repeat glyph.",
    "fallout-pipboy": "Single slip — vol MISSED (box landed on a headphone jack; real knob is the large top-right dial). Everything else correct. Fix: isolated vol-knob detection.",
    "ps1-crunchy": "Single slip — vol MISSED (box on the visualizer screen; real knob is the separate bottom-left circle). Everything else correct. Fix: isolated vol-knob detection.",
    "wmp-quicksilver": "Single slip — vol MISSED (box on the empty knob socket; the actual knob asset sits separately below). Everything else correct. Fix: isolated vol-knob detection.",
    "myst-arcanum": "Single slip — next MISSED (box on a blank decorative button; real next is immediately right). Everything else correct. Fix: transport positional re-assignment.",
    "diablo-gothic": "Perfect — all 10 controls on target. No fix needed.",
    "fa-pod": "Perfect — all 10 controls on target. No fix needed.",
    "fallout-vault": "Perfect — all 10 controls on target. No fix needed.",
    "n64-cutscene": "Perfect — all 10 controls on target. No fix needed.",
}

VCLR = {"CORRECT": "#3ddc84", "MISSED": "#ff9f40", "WRONG-CONTROL": "#ff5c5c",
        "WRONG-LOCATION": "#ff5c5c"}

rows = []
for sid, d in res.items():
    p = d["parsed"]
    rows.append((p["mapping_score_0_10"], sid, d, p))
rows.sort(key=lambda r: r[0])  # worst first

def card(score, sid, d, p):
    tmpl = "templated" if d["templated"] else "templateless"
    ctrls = p["controls"]
    bad = [k for k, v in ctrls.items() if v["verdict"] != "CORRECT"]
    chips = ""
    for k, v in ctrls.items():
        c = VCLR.get(v["verdict"], "#888")
        chips += (f'<div class="ctrl"><span class="dot" style="background:{c}"></span>'
                  f'<b>{k}</b> <span class="vd" style="color:{c}">{v["verdict"]}</span>'
                  f'<div class="note">{html.escape(v["note"])}</div></div>')
    sev = "#ff5c5c" if score <= 3 else ("#ff9f40" if score <= 7 else "#3ddc84")
    return f'''
    <section class="skin">
      <div class="hd">
        <div class="title"><span class="score" style="background:{sev}">{score}/10</span>
          <h2>{sid}</h2><span class="tag">{tmpl}</span>
          <span class="nbad">{len(bad)} off</span></div>
        <div class="concl">{html.escape(CONCLUSION.get(sid, ""))}</div>
      </div>
      <div class="body">
        <a href="{sid}-vlm.jpg" target="_blank"><img src="{sid}-vlm.jpg" alt="{sid}"></a>
        <div class="ctrls">{chips}</div>
      </div>
    </section>'''

cards = "\n".join(card(*r) for r in rows)
n_bad = sum(1 for r in rows if r[0] <= 3)
n_mid = sum(1 for r in rows if 4 <= r[0] <= 7)
n_good = sum(1 for r in rows if r[0] >= 8)
total_cost = sum(d["usage"]["cost"] for _, _, d, _ in rows)

doc = f'''<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>gen12 mapping — confirm issues</title>
<style>
:root{{color-scheme:dark}}
*{{box-sizing:border-box}}
body{{margin:0;background:#0d0f12;color:#e6e8eb;font:14px/1.5 -apple-system,system-ui,sans-serif}}
header{{padding:20px 24px;border-bottom:1px solid #24282e;position:sticky;top:0;background:#0d0f12ee;backdrop-filter:blur(8px);z-index:5}}
h1{{margin:0 0 6px;font-size:20px}}
.sub{{color:#9aa0a8;font-size:13px}}
.legend{{display:flex;gap:14px;margin-top:10px;flex-wrap:wrap;font-size:12px}}
.legend span{{display:flex;align-items:center;gap:5px}}
.legend i{{width:10px;height:10px;border-radius:50%;display:inline-block}}
.wrap{{max-width:1180px;margin:0 auto;padding:16px}}
.skin{{border:1px solid #24282e;border-radius:12px;margin:16px 0;overflow:hidden;background:#14171b}}
.hd{{padding:14px 16px;border-bottom:1px solid #24282e}}
.title{{display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
.title h2{{margin:0;font-size:17px;font-family:ui-monospace,monospace}}
.score{{font-weight:700;color:#0d0f12;padding:2px 9px;border-radius:20px;font-size:13px}}
.tag{{font-size:11px;color:#9aa0a8;border:1px solid #333;border-radius:20px;padding:1px 8px}}
.nbad{{font-size:11px;color:#ff9f40;margin-left:auto}}
.concl{{margin-top:10px;color:#c8cdd3;font-size:13.5px;max-width:80ch}}
.body{{display:flex;gap:16px;padding:16px;flex-wrap:wrap}}
.body img{{width:100%;max-width:520px;border-radius:8px;border:1px solid #24282e;flex:1 1 380px}}
.ctrls{{flex:1 1 320px;display:flex;flex-direction:column;gap:7px;min-width:280px}}
.ctrl{{border-left:2px solid #24282e;padding:2px 0 2px 10px}}
.ctrl b{{font-family:ui-monospace,monospace;font-size:12.5px}}
.dot{{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:5px}}
.vd{{font-size:11px;font-weight:600}}
.note{{color:#8a9099;font-size:12px;margin-top:1px}}
</style></head><body>
<header>
  <h1>gen12 control mapping — confirm my read on each skin</h1>
  <div class="sub">VLM semantic audit (gemini-2.5-pro via openrouter/router/vision, ${total_cost:.2f}). Worst-first. Boxes = what the deterministic extractor mapped; verdict = whether that box sits on the right control. <b>{n_bad} disasters (≤3) · {n_mid} mid (4–7) · {n_good} good (≥8)</b>. Confirm or correct any card.</div>
  <div class="legend">
    <span><i style="background:#3ddc84"></i>CORRECT — box on right control</span>
    <span><i style="background:#ff9f40"></i>MISSED — control undetected / box on nothing</span>
    <span><i style="background:#ff5c5c"></i>WRONG-CONTROL — box on a different control</span>
  </div>
</header>
<div class="wrap">{cards}</div>
</body></html>'''

out = HERE / "mapping-confirm.html"
out.write_text(doc)
print("wrote", out)
