#!/usr/bin/env python3
"""Call fal openrouter/router/vision (Gemini 2.5 Pro) for the semantic control-mapping
audit. Reads urls.txt (skin, uploaded-image-url pairs written by the shell upload step),
sends one call per skin with the labeled overlay + a structured-JSON verdict prompt,
writes mapping-audit/results.json. Read-only w.r.t. the rest of gen12 — only touches
files inside mapping-audit/."""
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CENTRAL_ENV = os.path.expanduser("~/dev/central/.env")

CONTROLS = ["playpause", "prev", "next", "repeat", "queue", "vol", "seek", "shuffle", "visualizer", "album_art"]
ROLE_HINT = {
    "playpause": "play/pause button (play triangle or pause bars icon)",
    "prev": "previous-track button (skip-back icon, usually |<< two left triangles + bar)",
    "next": "next-track button (skip-forward icon, usually >>| two right triangles + bar)",
    "repeat": "repeat/loop button (circular-arrows icon)",
    "queue": "queue/playlist button (list/hamburger icon)",
    "vol": "volume knob (a rotatable circular knob/dial, usually with a grip texture or pointer)",
    "seek": "seek/scrub slider (a long horizontal or diagonal groove/track/slot the playhead moves along)",
    "shuffle": "shuffle button (crossed-arrows icon)",
    "visualizer": "visualizer screen/panel (a rectangular display area, often dark, for an audio visualization)",
    "album_art": "album art screen/panel (a rectangular display area showing cover art)",
}


def get_fal_key():
    with open(CENTRAL_ENV) as f:
        for line in f:
            if line.startswith("FAL_KEY="):
                return line.strip().split("=", 1)[1]
    raise RuntimeError("FAL_KEY not found")


def build_prompt(skin, templated):
    ctrl_lines = "\n".join(f"- {cid}: {ROLE_HINT[cid]}" for cid in CONTROLS)
    return f"""This is a screenshot of a music-player skin (theme: "{skin}") with 10 labeled colored bounding boxes drawn over the painted artwork. Each box has a small text label in its top-left corner naming the control it claims to identify.

The 10 labels and what each SHOULD be pointing at:
{ctrl_lines}

For EACH of the 10 labels, look at exactly what is inside/under that colored box in the painted art, and classify it as ONE of:
- "CORRECT": the box sits on the real painted control matching its label (reasonable framing, mostly on-target)
- "WRONG-LOCATION": the box is on empty background / whitespace / an unrelated area — no matching control is under it, even though the right kind of control might exist elsewhere in the image
- "WRONG-CONTROL": the box is clearly sitting on a DIFFERENT control than its label (e.g. the "prev" box is actually on the next-track icon, or the "seek" box is on the volume knob)
- "MISSED": you can see the real control it should be labeling elsewhere in the painted art, but the box is not on it (this is a specific case of WRONG-LOCATION/WRONG-CONTROL — use this when you can point to where the real control actually is)

Respond with ONLY valid JSON (no markdown fences, no commentary outside the JSON), in exactly this shape:
{{
  "controls": {{
    "playpause": {{"verdict": "CORRECT|WRONG-LOCATION|WRONG-CONTROL|MISSED", "note": "one short sentence: what's actually under the box, and where the real control is if MISSED/WRONG"}},
    "prev": {{...}},
    "next": {{...}},
    "repeat": {{...}},
    "queue": {{...}},
    "vol": {{...}},
    "seek": {{...}},
    "shuffle": {{...}},
    "visualizer": {{...}},
    "album_art": {{...}}
  }},
  "mapping_score_0_10": <integer, 10 = every box on its correct control>,
  "summary": "one-line overall summary of the mapping quality for this skin"
}}"""


def call_vision(fal_key, image_url, prompt):
    payload = json.dumps({
        "prompt": prompt,
        "image_urls": [image_url],
        "model": "google/gemini-2.5-pro",
        "reasoning": True,
        "temperature": 0.1,
        "max_tokens": 3000,
    }).encode()
    req = urllib.request.Request(
        "https://fal.run/openrouter/router/vision",
        data=payload,
        headers={"Authorization": f"Key {fal_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def main():
    urls_path = os.path.join(HERE, "urls.txt")
    pairs = []
    with open(urls_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            skin, url = line.split(None, 1)
            pairs.append((skin, url))

    manifest = {e["skin"]: e for e in json.load(open(os.path.join(HERE, "overlay_manifest.json")))}
    fal_key = get_fal_key()

    results = {}
    total_cost_calls = 0
    for skin, url in pairs:
        templated = manifest.get(skin, {}).get("templated")
        prompt = build_prompt(skin, templated)
        print(f"[calling] {skin} ...", file=sys.stderr)
        for attempt in range(3):
            try:
                out = call_vision(fal_key, url, prompt)
                raw_text = out.get("output", "")
                parsed = extract_json(raw_text)
                results[skin] = {
                    "skin": skin,
                    "templated": templated,
                    "image_url": url,
                    "model": "google/gemini-2.5-pro (via openrouter/router/vision)",
                    "raw_output": raw_text,
                    "parsed": parsed,
                    "usage": out.get("usage"),
                }
                total_cost_calls += 1
                print(f"[ok] {skin}: score={parsed.get('mapping_score_0_10')}", file=sys.stderr)
                break
            except Exception as e:
                print(f"[retry {attempt}] {skin}: {e}", file=sys.stderr)
                time.sleep(2)
        else:
            results[skin] = {"skin": skin, "error": "failed after 3 attempts"}
        time.sleep(0.5)

    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n{total_cost_calls}/{len(pairs)} VLM calls succeeded. Wrote results.json", file=sys.stderr)


if __name__ == "__main__":
    main()
