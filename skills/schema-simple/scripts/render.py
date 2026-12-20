#!/usr/bin/env python3
"""Render a simple, readable explanation PNG from a JSON spec.

Usage: python3 render.py spec.json out.png
Layouts: steps (horizontal|vertical), before_after, cards, compare.
Text is wrapped and boxes are sized automatically: nothing overlaps.
Warnings (stderr) flag specs that break the simplicity rules.
"""
import json, os, re, shutil, subprocess, sys, textwrap

W = 1600
M = 70                      # outer margin
FONT = "Helvetica, Arial, sans-serif"
INK, MUTED, LINE, BG = "#0f172a", "#475569", "#cbd5e1", "#f8fafc"
ACCENT, ACCENT_BG = "#2563eb", "#eff6ff"
HL, HL_BG = "#d97706", "#fffbeb"
# bad/good: the two ends of everyday grade labels (Nutri-Score, EU energy label): dark green vs
# red-orange, also the red/green pair colour-blind readers can still tell apart
BAD, BAD_BG, BAD_LINE = "#b5301a", "#fde6de", "#f4a58f"
GOOD, GOOD_BG, GOOD_LINE = "#027a3d", "#dcf3e6", "#7cc8a0"
MID, MID_BG = "#a16207", "#fef6d8"

out = []
warnings = []


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(text, width_px, size, bold=False):
    if not text:
        return []
    # espaces insécables : jamais « V » ou « : » seul en début de ligne
    text = re.sub(r"(?<=\d) (?=\d|[A-Za-zµ€%°]{1,3}\b)", "\u00a0", str(text))
    text = re.sub(r" (?=[:;!?»%])", "\u00a0", text)
    text = re.sub(r"(?<=«) ", "\u00a0", text)
    per_char = size * (0.5 if bold else 0.47)   # Helvetica, conservative
    return textwrap.wrap(str(text), max(8, int(width_px / per_char))) or [""]


def text(x, y, s, size, weight="normal", fill=INK, anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="{FONT}" font-size="{size}" '
               f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{st}>{esc(s)}</text>')


def lines(x, y, ls, size, weight="normal", fill=INK, anchor="start", lh=1.3, italic=False):
    for i, s in enumerate(ls):
        text(x, y + i * size * lh, s, size, weight, fill, anchor, italic)
    return len(ls) * size * lh


def rect(x, y, w, h, fill, stroke="none", sw=0, rx=14, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def circle(cx, cy, r, fill, label):
    out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r}" fill="{fill}"/>')
    text(cx, cy + r * 0.36, label, int(r * 0.95), "bold", "#ffffff", "middle")


# ---------- icons: Tabler (MIT) by name, or a local .svg path ----------
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_CACHE = os.path.join(SKILL_DIR, "icons")
TABLER = "https://cdn.jsdelivr.net/npm/@tabler/icons@3.59.0/icons/outline/{}.svg"


def load_icon(ref):
    """Return (viewBox, inner_svg, is_tabler)."""
    path = os.path.expanduser(ref)
    if not ref.endswith(".svg"):
        for cand in (os.path.join(SKILL_DIR, "assets", ref + ".svg"),):
            if os.path.exists(cand):
                path = cand
    if path.endswith(".svg") and os.path.exists(path):
        raw, tabler = open(path, encoding="utf-8").read(), False
    else:
        os.makedirs(ICON_CACHE, exist_ok=True)
        cached = os.path.join(ICON_CACHE, ref + ".svg")
        if not os.path.exists(cached):
            import urllib.request
            try:
                with urllib.request.urlopen(TABLER.format(ref), timeout=15) as resp:
                    open(cached, "wb").write(resp.read())
            except Exception:
                sys.exit(f"icône introuvable : « {ref} » — nom Tabler (tabler.io/icons) ou chemin .svg")
        raw, tabler = open(cached, encoding="utf-8").read(), True
    vb = re.search(r'viewBox="([^"]+)"', raw)
    inner = re.sub(r"(?s)^.*?<svg[^>]*>|</svg>\s*$", "", raw)
    inner = re.sub(r'<path stroke="none" d="M0 0h24v24H0z" fill="none"\s*/>', "", inner)
    return (vb.group(1) if vb else "0 0 24 24"), inner, tabler


def icon(ref, cx, cy, size, color):
    vb, inner, tabler = load_icon(ref)
    style = (f' fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
             f'stroke-linejoin="round"') if tabler else f' color="{color}"'  # assets may use currentColor
    out.append(f'<svg x="{cx - size / 2:.0f}" y="{cy - size / 2:.0f}" width="{size}" height="{size}" '
               f'viewBox="{vb}"{style}>{inner}</svg>')


def arrow(x1, y1, x2, y2, color=MUTED, sw=3):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    bx, by = x2 - 12 * math.cos(a), y2 - 12 * math.sin(a)
    out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="{color}" stroke-width="{sw}"/>')
    p = [(x2, y2), (bx + 8 * math.sin(a), by - 8 * math.cos(a)), (bx - 8 * math.sin(a), by + 8 * math.cos(a))]
    out.append('<polygon points="' + " ".join(f"{px:.0f},{py:.0f}" for px, py in p) + f'" fill="{color}"/>')


# ---------- item box: optional number, bold title, body text ----------
def item_metrics(it, w, numbered, top_icon=False):
    if top_icon:
        t = wrap(it.get("title", ""), w - 40, 22, True)
        b = wrap(it.get("text", ""), w - 40, 18)
        return t, b, 24 + 120 + 22 + len(t) * 22 * 1.3 + (8 if b else 0) + len(b) * 18 * 1.35 + 24
    side = 84 if it.get("icon") else (60 if numbered else 0)
    inner = w - 48 - side
    t = wrap(it.get("title", ""), inner, 22, True)
    b = wrap(it.get("text", ""), inner, 18)
    h = 28 + len(t) * 22 * 1.3 + (8 if t and b else 0) + len(b) * 18 * 1.35 + 22
    return t, b, max(h, 100 if it.get("icon") else (76 if numbered else 60))


def badge(cx, cy, num, color):
    out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="16" fill="{color}" stroke="#ffffff" stroke-width="3"/>')
    text(cx, cy + 6, str(num), 16, "bold", "#ffffff", "middle")


def item_box(x, y, w, h, it, t, b, num=None, tone=None, top_icon=False):
    hl = it.get("highlight")
    fill, stroke, sw = "#ffffff", LINE, 2
    if tone == "bad":
        stroke = BAD_LINE
    if tone == "good":
        stroke = GOOD_LINE
    if hl:
        fill, stroke, sw = HL_BG, HL, 3.5
    rect(x, y, w, h, fill, stroke, sw)
    col, tint = (HL, "#fef3c7") if hl else (ACCENT, "#dbeafe")
    if top_icon:
        cx, cy = x + w / 2, y + 24 + 60
        out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="60" fill="{tint}"/>')
        if it.get("icon"):
            icon(it["icon"], cx, cy, 70, col)
        if num is not None:
            badge(cx + 46, cy - 46, num, col)
        ty = y + 24 + 120 + 22 + 22 * 0.75
        ty += lines(cx, ty, t, 22, "bold", INK, "middle")
        if b:
            lines(cx, ty + 6, b, 18, "normal", MUTED, "middle", lh=1.35)
        return
    tx = x + 24
    if it.get("icon"):
        out.append(f'<circle cx="{x + 56:.0f}" cy="{y + 50:.0f}" r="34" fill="{tint}"/>')
        icon(it["icon"], x + 56, y + 50, 40, col)
        if num is not None:
            badge(x + 82, y + 24, num, col)
        tx = x + 108
    elif num is not None:
        circle(x + 44, y + 44, 22, HL if hl else ACCENT, str(num))
        tx = x + 84
    cy = y + 28 + 22 * 0.75
    cy += lines(tx, cy, t, 22, "bold", INK)
    if b:
        lines(tx, cy + 6, b, 18, "normal", MUTED, lh=1.35)


# ---------- layouts ----------
def layout_steps(spec, y):
    items = spec["items"]
    horizontal = spec.get("direction", "horizontal" if len(items) <= 4 else "vertical") == "horizontal"
    if horizontal:
        gap = 56
        w = (W - 2 * M - gap * (len(items) - 1)) / len(items)
        top = any(it.get("icon") for it in items)
        ms = [item_metrics(it, w, True, top) for it in items]
        h = max(m[2] for m in ms)
        flow = spec.get("flow_color")
        ay = y + 84 if top else y + h / 2
        for i, (it, (t, b, _)) in enumerate(zip(items, ms)):
            x = M + i * (w + gap)
            item_box(x, y, w, h, it, t, b, i + 1, top_icon=top)
            if i < len(items) - 1:
                arrow(x + w + 6, ay, x + w + gap - 6, ay, flow or MUTED, 6 if flow else 3)
        return y + h
    w = W - 2 * M
    flow = spec.get("flow_color")
    for i, it in enumerate(items):
        t, b, h = item_metrics(it, w, True)
        item_box(M, y, w, h, it, t, b, i + 1)
        y += h
        if i < len(items) - 1:
            arrow(W / 2, y + 6, W / 2, y + 38, flow or MUTED, 6 if flow else 3)
            y += 44
    return y


def layout_cards(spec, y):
    """Unordered ideas: grid (2 per row, 3 for 3/5/6 items), big icon on top, no numbers."""
    items, gap = spec["items"], 24
    n = len(items)
    cols = 1 if n == 1 else 3 if n in (3, 5, 6) else 2
    w = (W - 2 * M - gap * (cols - 1)) / cols
    top = any(it.get("icon") for it in items)
    for r in range(0, n, cols):
        row = items[r:r + cols]
        ms = [item_metrics(it, w, False, top) for it in row]
        h = max(m[2] for m in ms)
        for i, (it, (t, b, _)) in enumerate(zip(row, ms)):
            item_box(M + i * (w + gap), y, w, h, it, t, b, top_icon=top)
        y += h + gap
    return y - gap


def layout_before_after(spec, y):
    gap = 110
    cw = (W - 2 * M - gap) / 2
    cols = [(spec["before"], M, BAD, BAD_BG, "bad"), (spec["after"], M + cw + gap, GOOD, GOOD_BG, "good")]
    ends = []
    for side, x, c, bg, tone in cols:
        rect(x, y, cw, 54, bg, rx=12)
        text(x + cw / 2, y + 36, side.get("label", ""), 24, "bold", c, "middle")
        yy = y + 74
        for it in side.get("items", []):
            t, b, h = item_metrics(it, cw, False)
            item_box(x, yy, cw, h, it, t, b, None, tone)
            yy += h + 14
        if side.get("verdict"):
            yy += 10
            yy += lines(x + cw / 2, yy + 24, wrap(side["verdict"], cw - 40, 21, True), 21, "bold", c, "middle")
        ends.append(yy)
    mid = M + cw + gap / 2
    arrow(mid - 34, y + 27, mid + 34, y + 27, INK)
    return max(ends)


def layout_compare(spec, y):
    cols, rows = spec["columns"], spec["rows"]
    hlc = spec.get("highlight_column")
    n = len(cols)
    first = (W - 2 * M) * (0.28 if n > 2 else 0.4)
    other = (W - 2 * M - first) / (n - 1)
    widths = [first] + [other] * (n - 1)
    xs = [M + sum(widths[:i]) for i in range(n)]
    # header, optional icon per column in the same tinted bubble as item boxes
    icons = spec.get("column_icons") or []
    hh = 100 if any(icons) else 64
    y0 = y
    rect(M, y, W - 2 * M, hh, "#ffffff", LINE, 2, rx=0)
    if hlc is not None:
        rect(xs[hlc], y, widths[hlc], hh, HL_BG, rx=0)
    for i, cname in enumerate(cols):
        col = HL if hlc == i else INK
        tx = xs[i] + 22
        if i < len(icons) and icons[i]:
            ic, tint = (HL, "#fef3c7") if hlc == i else (ACCENT, "#dbeafe")
            out.append(f'<circle cx="{tx + 34:.0f}" cy="{y + hh / 2:.0f}" r="34" fill="{tint}"/>')
            icon(icons[i], tx + 34, y + hh / 2, 40, ic)
            tx += 84
        text(tx, y + hh / 2 + 7, cname, 20, "bold", col)
    y += hh
    body = []
    for r in rows:
        cells = [wrap(c.get("text", "") if isinstance(c, dict) else c, widths[i] - 44, 18, i == 0)
                 for i, c in enumerate(r)]
        h = max(len(c) for c in cells) * 18 * 1.35 + 34
        body.append((cells, h, [c.get("level") if isinstance(c, dict) else None for c in r]))
    total = sum(h for _, h, _ in body)
    if hlc is not None and any(any(lv) for _, _, lv in body):
        warnings.append("compare : feux (level) + highlight_column = deux emphases, garde-en une")
    rect(M, y, W - 2 * M, total, "#ffffff", LINE, 2, rx=0)
    if hlc is not None:
        rect(xs[hlc], y, widths[hlc], total, HL_BG, rx=0)
    tones = {"good": (GOOD, GOOD_BG), "mid": (MID, MID_BG), "bad": (BAD, BAD_BG)}
    for k, (cells, h, levels) in enumerate(body):
        for i, lv in enumerate(levels):
            if lv in tones:
                rect(xs[i] + 1, y + 1, widths[i] - 2, h - 2, tones[lv][1], rx=0)
        if k:
            out.append(f'<line x1="{M}" y1="{y:.0f}" x2="{W - M}" y2="{y:.0f}" stroke="{LINE}" stroke-width="1.5"/>')
        for i, c in enumerate(cells):
            top = y + (h - len(c) * 18 * 1.35) / 2 + 18 * 0.95
            lv = levels[i] if i < len(levels) else None
            fill = INK if i == 0 else (tones[lv][0] if lv in tones else MUTED)
            lines(xs[i] + 22, top, c, 18, "bold" if i == 0 or lv in tones else "normal", fill, lh=1.35)
        y += h
    if hlc is not None:  # one amber frame from header to last row
        rect(xs[hlc], y0, widths[hlc], y - y0, "none", HL, 3, rx=0)
    return y


def layout_scene(spec, y):
    """Illustrated scene: zones (house, box), flows (thick paths), objects (icons) + numbered legend."""
    sc = spec["scene"]
    H, X0 = sc.get("height", 520), M
    for z in sc.get("zones", []):
        zx, zy, zw, zh = X0 + z["x"], y + z["y"], z["w"], z["h"]
        if z.get("type") == "house":
            roof = z.get("roof", zh * 0.32)
            pts = [(zx, zy + roof), (zx + zw / 2, zy), (zx + zw, zy + roof), (zx + zw, zy + zh), (zx, zy + zh)]
            out.append('<polygon points="' + " ".join(f"{a:.0f},{b:.0f}" for a, b in pts) +
                       '" fill="#ffffff" stroke="#94a3b8" stroke-width="4" stroke-linejoin="round"/>')
            out.append(f'<line x1="{zx - 30:.0f}" y1="{zy + zh:.0f}" x2="{zx + zw + 30:.0f}" y2="{zy + zh:.0f}" stroke="#94a3b8" stroke-width="4"/>')
        else:
            rect(zx, zy, zw, zh, z.get("fill", "#f1f5f9"), "#cbd5e1", 2, 16, z.get("dash"))
        if z.get("label"):
            text(zx + zw / 2, zy + (z.get("roof", zh * 0.32) * 0.62 if z.get("type") == "house" else 30),
                 z["label"], 20, "bold", MUTED, "middle")
    if sc.get("ground"):
        out.append(f'<line x1="{X0}" y1="{y + sc["ground"]:.0f}" x2="{W - M}" y2="{y + sc["ground"]:.0f}" stroke="#94a3b8" stroke-width="4"/>')
    for f in sc.get("flows", []):
        c, pts = f.get("color", "#f59e0b"), [(X0 + a, y + b) for a, b in f["points"]]
        d = "M " + " L ".join(f"{a:.0f} {b:.0f}" for a, b in pts)
        out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{f.get("width", 9)}" '
                   f'stroke-linecap="round" stroke-linejoin="round"/>')
        for (a1, b1), (a2, b2) in zip(pts, pts[1:]):
            if ((a2 - a1) ** 2 + (b2 - b1) ** 2) ** 0.5 > 90:
                mx, my = (a1 + a2) / 2, (b1 + b2) / 2
                import math
                ang = math.atan2(b2 - b1, a2 - a1)
                tri = [(mx + 13 * math.cos(ang), my + 13 * math.sin(ang)),
                       (mx - 9 * math.cos(ang) + 11 * math.sin(ang), my - 9 * math.sin(ang) - 11 * math.cos(ang)),
                       (mx - 9 * math.cos(ang) - 11 * math.sin(ang), my - 9 * math.sin(ang) + 11 * math.cos(ang))]
                out.append('<polygon points="' + " ".join(f"{a:.0f},{b:.0f}" for a, b in tri) + f'" fill="{f.get("arrow", "#92400e")}"/>')
    for ob in sc.get("objects", []):
        cx, cy, sz = X0 + ob["x"], y + ob["y"], ob.get("size", 110)
        hl = ob.get("highlight")
        if hl:
            out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{sz * 0.66:.0f}" fill="{HL_BG}" stroke="{HL}" stroke-width="4"/>')
        elif ob.get("backdrop", True):
            out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{sz * 0.62:.0f}" fill="#ffffff" stroke="#e2e8f0" stroke-width="2"/>')
        icon(ob["icon"], cx, cy, sz, ob.get("color", HL if hl else ACCENT))
        bare = not hl and not ob.get("backdrop", True)
        if ob.get("num") is not None:
            off = 0.3 if bare else 0.5
            badge(cx - sz * off, cy - sz * (0.42 if bare else 0.5), ob["num"], HL if hl else ACCENT)
        if ob.get("label"):
            ly = cy + sz * (0.5 if bare else 0.66) + 26
            for i, l in enumerate(wrap(ob["label"], ob.get("label_width", 220), 19, True)):
                out.append(f'<text x="{cx:.0f}" y="{ly + i * 24:.0f}" font-family="{FONT}" font-size="19" '
                           f'font-weight="bold" fill="{INK}" text-anchor="middle" stroke="{BG}" '
                           f'stroke-width="6" paint-order="stroke">{esc(l)}</text>')
    y += H
    items = spec.get("items", [])
    if items:
        y += 28
        gap = 20
        w = (W - 2 * M - gap * (len(items) - 1)) / len(items)
        ms = [item_metrics(it, w, True) for it in items]
        h = max(m[2] for m in ms)
        for i, (it, (t, b, _)) in enumerate(zip(items, ms)):
            item_box(M + i * (w + gap), y, w, h, it, t, b, it.get("num", i + 1))
        y += h
    return y


LAYOUTS = {"scene": layout_scene, "steps": layout_steps, "cards": layout_cards,
           "before_after": layout_before_after, "compare": layout_compare}


def check(spec):
    lay = spec.get("layout")
    if lay not in LAYOUTS:
        sys.exit(f"layout inconnu : {lay} (choix : {', '.join(LAYOUTS)})")
    if len(spec.get("title", "")) > 80:
        warnings.append("titre > 80 caractères : une seule phrase, la conclusion")
    n = len(spec.get("items", [])) or len(spec.get("rows", [])) or \
        max(len(spec.get("before", {}).get("items", [])), len(spec.get("after", {}).get("items", [])))
    if n > 6:
        warnings.append(f"{n} blocs : au-delà de 4-5, regroupe ou coupe en deux images")
    for it in spec.get("items", []) + spec.get("before", {}).get("items", []) + spec.get("after", {}).get("items", []):
        if len(it.get("text", "")) > 110:
            warnings.append(f"texte long ({len(it['text'])} car.) : « {it.get('title', '')} » — vise < 90")
    hl = sum(1 for it in spec.get("items", []) if it.get("highlight"))
    if hl > 1:
        warnings.append(f"{hl} éléments surlignés : un seul, sinon plus rien ne ressort")


def render(spec):
    check(spec)
    y = 40
    y += lines(W / 2, y + 40, wrap(spec["title"], W - 2 * M, 40, True), 40, "bold", INK, "middle", 1.2)
    if spec.get("subtitle"):
        y += 6 + lines(W / 2, y + 28, wrap(spec["subtitle"], W - 2 * M - 100, 22), 22, "normal", MUTED, "middle")
    y += 42
    y = LAYOUTS[spec["layout"]](spec, y)
    if spec.get("takeaway"):
        y += 36
        tl = wrap(spec["takeaway"], W - 2 * M - 80, 24, True)
        h = len(tl) * 24 * 1.3 + 44
        rect(M, y, W - 2 * M, h, INK, rx=16)
        lines(W / 2, y + 22 + 24, tl, 24, "bold", "#f8fafc", "middle")
        y += h
    if spec.get("footer"):
        y += 22
        y += lines(W / 2, y + 16, wrap(spec["footer"], W - 2 * M, 15), 15, "normal", "#64748b", "middle", italic=True)
    H = int(y + 40)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>' + "".join(out) + "</svg>")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    svg = render(spec)
    dst = sys.argv[2]
    svg_path = dst[:-4] + ".svg" if dst.endswith(".png") else dst + ".svg"
    open(svg_path, "w", encoding="utf-8").write(svg)
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(W), svg_path, "-o", dst], check=True)
    else:
        try:
            import cairosvg
            cairosvg.svg2png(url=svg_path, write_to=dst, output_width=W)
        except ImportError:
            sys.exit("Aucun moteur PNG : brew install librsvg (ou pip install cairosvg). SVG écrit : " + svg_path)
    import os
    os.remove(svg_path)
    for w in warnings:
        print("ATTENTION :", w, file=sys.stderr)
    print(dst)


if __name__ == "__main__":
    main()
