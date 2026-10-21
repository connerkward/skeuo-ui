#!/usr/bin/env python3
"""Generate FRESH labeled control-box overlays for the semantic mapping audit.

Draws each control's `device` rect (fraction of paint.png's full W/H — same math
build_player.py uses: px = x*W, py = y*H, pw = w*W, ph = h*H; verified against
build_dashboard.py's gen_detect_overlay) as a labeled, colored box on top of the
current paint.png. Read-only w.r.t. assets-<skin>/ — writes only into mapping-audit/.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

ROSTER = [
    "fa-pod", "fa-sky", "wmp-quicksilver", "wmp-vario", "steam-porthole",
    "myst-arcanum", "fallout-pipboy", "fallout-vault", "wc-goldshield",
    "diablo-gothic", "ps1-crunchy", "n64-cutscene", "claymation", "biomech-giger",
]

# distinct colors per control-id slot so overlapping/adjacent boxes stay legible
PALETTE = [
    (255, 60, 60), (60, 200, 255), (255, 200, 40), (140, 255, 90),
    (255, 110, 220), (110, 140, 255), (255, 150, 60), (60, 255, 190),
    (220, 90, 255), (255, 255, 255),
]


def _font(size):
    for path in (
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def gen_overlay(skin):
    d = os.path.join(ROOT, f"assets-{skin}")
    paint_path = os.path.join(d, "paint.png")
    reg_path = os.path.join(d, "regions.json")
    if not os.path.exists(paint_path) or not os.path.exists(reg_path):
        print(f"[skip] {skin}: missing paint.png or regions.json")
        return None

    reg = json.load(open(reg_path))
    regions = reg.get("regions", {})
    templated = reg.get("templated")

    im = Image.open(paint_path).convert("RGB")
    W, H = im.size
    draw = ImageDraw.Draw(im)
    font = _font(max(18, W // 70))

    n_missing = 0
    for i, (cid, r) in enumerate(sorted(regions.items())):
        color = PALETTE[i % len(PALETTE)]
        box = r.get("device") if isinstance(r, dict) else None
        if not box:
            n_missing += 1
            continue
        x, y, w, h = box
        x0, y0, x1, y1 = x * W, y * H, (x + w) * W, (y + h) * H
        sw = max(4, W // 300)
        draw.rectangle([x0, y0, x1, y1], outline=color, width=sw)
        label = cid
        tb = draw.textbbox((0, 0), label, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pad = 6
        lx0, ly0 = x0, max(0, y0 - th - pad * 2 - 4)
        draw.rectangle([lx0, ly0, lx0 + tw + pad * 2, ly0 + th + pad * 2], fill=(10, 10, 10))
        draw.rectangle([lx0, ly0, lx0 + tw + pad * 2, ly0 + th + pad * 2], outline=color, width=2)
        draw.text((lx0 + pad, ly0 + pad - tb[1]), label, fill=color, font=font)

    out_path = os.path.join(HERE, f"{skin}-overlay.png")
    im.save(out_path)
    print(f"[ok] {skin}: {len(regions)} controls ({n_missing} missing device rect), templated={templated} -> {out_path}")
    return {
        "skin": skin,
        "templated": templated,
        "n_controls": len(regions),
        "n_missing_device": n_missing,
        "control_ids": sorted(regions.keys()),
        "overlay_path": out_path,
    }


if __name__ == "__main__":
    manifest = []
    for skin in ROSTER:
        info = gen_overlay(skin)
        if info:
            manifest.append(info)
    with open(os.path.join(HERE, "overlay_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\n{len(manifest)}/{len(ROSTER)} overlays generated.")
