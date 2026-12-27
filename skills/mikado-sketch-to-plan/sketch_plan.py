#!/usr/bin/env python3
"""Draw a scale plan from the readings of a hand survey sketch, and check the numbers.

Input: a JSON model (see model.example.json). All lengths are in centimetres.
Output: NAME.svg, NAME.dxf (R12, 1 unit = 1 cm) and NAME.checks.json.
With --final: also NAME.compare.svg and NAME.compare.json, the sketch against the drawn plan.
Needs only the Python standard library.
"""
import argparse
import copy
import json
import pathlib
import statistics
import sys
from html import escape

OPPOSITE = {"right": "E", "left": "W", "below": "S", "above": "N"}


def place(model):
    """Return {room id: (x, y, w, h)}. y grows downwards, as on the sheet."""
    done = {}
    for r in model["rooms"]:
        if r["id"] in done:
            raise ValueError(f"room id used twice: {r['id']}")
        w, h = float(r["w"]), float(r["h"])
        if w <= 0 or h <= 0:
            raise ValueError(f"room {r['id']} needs a positive w and h")
        if "at" in r:
            x, y = r["at"]
        else:
            p = r["place"]
            if p["of"] not in done:
                raise ValueError(f"room {r['id']} is placed next to {p['of']}, which is not placed yet")
            ox, oy, ow, oh = done[p["of"]]
            gap, shift, far = p.get("gap", 0), p.get("shift", 0), p.get("align") == "end"
            side = p["side"]
            if side in ("right", "left"):
                x = ox + ow + gap if side == "right" else ox - gap - w
                y = (oy + oh - h if far else oy) + shift
            elif side in ("below", "above"):
                y = oy + oh + gap if side == "below" else oy - gap - h
                x = (ox + ow - w if far else ox) + shift
            else:
                raise ValueError(f"unknown side: {side}")
        done[r["id"]] = (float(x), float(y), w, h)
    return done


def span(o, box):
    """Start and end of an opening along its wall. The offset is None when nobody measured it."""
    x, y, w, h = box
    length = w if o["side"] in "NS" else h
    width = float(o["width"])
    off = o.get("offset")
    if off is None:
        return (length - width) / 2, (length + width) / 2, length
    start = length - off - width if o.get("from") == "end" else float(off)
    return start, start + width, length


def check(model, boxes):
    out = []
    tol = model.get("tolerance", 3)

    def add(level, kind, text):
        out.append({"level": level, "kind": kind, "text": text})

    for c in model.get("chains", []):
        diff = round(sum(c["parts"]) - c["total"], 1)
        t = c.get("tolerance", tol)
        bad = "ask" if c.get("soft") else "problem"
        add("ok" if abs(diff) <= t else bad, "chain",
            f"{c['name']}: {' + '.join(map(str, c['parts']))} = {round(sum(c['parts']), 1)}, "
            f"sketch says {c['total']}, difference {diff:+}")
    rooms = {r["id"]: r for r in model["rooms"]}
    by_wall = {}
    for o in model.get("openings", []):
        name = f"{o['type']} {o['width']} on side {o['side']} of {o['room']}"
        a, b, length = span(o, boxes[o["room"]])
        if a < -tol or b > length + tol:
            add("problem", "fit", f"{name} does not fit: {a:.0f} to {b:.0f} on a wall of {length:.0f}")
        if o.get("offset") is None:
            add("ask", "position", f"{name}: position not measured, drawn in the middle")
        else:
            by_wall.setdefault((o["room"], o["side"]), []).append((a, b, name))
        top = (o.get("height") or 0) + (o.get("sill") or 0)
        clear = rooms[o["room"]].get("height")
        if clear and top > clear:
            add("problem", "height", f"{name}: top at {top}, but the room is only {clear} high")
    for spans in by_wall.values():
        spans.sort()
        for (a0, b0, n0), (a1, b1, n1) in zip(spans, spans[1:]):
            if a1 < b0 - tol:
                add("problem", "overlap", f"{n0} overlaps {n1} by {b0 - a1:.0f}")
    ids = list(boxes)
    for i, p in enumerate(ids):
        for q in ids[i + 1:]:
            ax, ay, aw, ah = boxes[p]
            bx, by, bw, bh = boxes[q]
            dx = min(ax + aw, bx + bw) - max(ax, bx)
            dy = min(ay + ah, by + bh) - max(ay, by)
            if dx > tol and dy > tol:
                add("problem", "overlap", f"rooms {p} and {q} overlap by {dx:.0f} x {dy:.0f}")
    # A sketch is not to scale, and it is often stretched in one direction, so each axis has its own scale.
    # This check only asks. It must never replace a number that is written on the sheet.
    for axis in ("w", "h"):
        ratios = [(r[axis] / r["drawn"][axis], r["id"], r[axis], r["drawn"][axis])
                  for r in model["rooms"] if (r.get("drawn") or {}).get(axis)]
        if len(ratios) < 3:
            continue
        mid = statistics.median(q for q, *_ in ratios)
        for q, rid, value, px in ratios:
            if not 0.6 <= q / mid <= 1.67:
                add("ask", "proportion", f"{rid}.{axis} = {value}, but it is drawn as about {px * mid:.0f}")
    for r in model.get("readings", []):
        if r.get("confidence") != "sure":
            alt = f" (could be {', '.join(map(str, r['alternatives']))})" if r.get("alternatives") else ""
            add("ask", "reading", f"{r['where']}: read as {r['value']}{alt}. {r.get('why', '')}".strip())
    return out


def outline(rects):
    """Edges of the union of rectangles, as line segments."""
    xs = sorted({v for a, b, c, d in rects for v in (a, c)})
    ys = sorted({v for a, b, c, d in rects for v in (b, d)})
    full = {(i, j) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
            if any(a <= xs[i] and xs[i + 1] <= c and b <= ys[j] and ys[j + 1] <= d for a, b, c, d in rects)}
    seg = []
    for i, j in full:
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
        for other, line in (((i, j - 1), (x0, y0, x1, y0)), ((i, j + 1), (x0, y1, x1, y1)),
                            ((i - 1, j), (x0, y0, x0, y1)), ((i + 1, j), (x1, y0, x1, y1))):
            if other not in full:
                seg.append(line)
    return seg


def shapes(model, boxes):
    t = model.get("outer_wall", 30)
    walls = [(x - t, y - t, x + w + t, y + h + t) for r in model["rooms"] if not r.get("open")
             for x, y, w, h in [boxes[r["id"]]]]
    ops = []
    for o in model.get("openings", []):
        x, y, w, h = boxes[o["room"]]
        a, b, _ = span(o, boxes[o["room"]])
        d = o.get("wall", t)
        rect = {"N": (x + a, y - d, x + b, y), "S": (x + a, y + h, x + b, y + h + d),
                "W": (x - d, y + a, x, y + b), "E": (x + w, y + a, x + w + d, y + b)}[o["side"]]
        ops.append((o, rect))
    return walls, ops


def svg(model, boxes, extra=()):
    walls, ops = shapes(model, boxes)
    every = walls + [(x, y, x + w, y + h) for x, y, w, h in [*boxes.values(), *extra]]
    x0, y0 = min(r[0] for r in every) - 60, min(r[1] for r in every) - 90
    x1, y1 = max(r[2] for r in every) + 60, max(r[3] for r in every) + 60
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" '
         f'width="{x1 - x0}" height="{y1 - y0}" font-family="Helvetica,Arial" font-size="17">',
         f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#fff"/>',
         f'<text x="{x0 + 20}" y="{y0 + 35}" font-size="24">{escape(model["name"])}</text>']
    s += [f'<rect x="{a}" y="{b}" width="{c - a}" height="{d - b}" fill="#8a8a8a"/>' for a, b, c, d in walls]
    for r in model["rooms"]:
        x, y, w, h = boxes[r["id"]]
        dash = ' stroke-dasharray="10 6"' if r.get("open") else ""
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#222" stroke-width="2"{dash}/>')
    for o, (a, b, c, d) in ops:
        col = {"door": "#d9822b", "window": "#2b7fd9"}.get(o["type"], "#999")
        dash = ' stroke-dasharray="6 4"' if o.get("offset") is None else ""
        s.append(f'<rect x="{a}" y="{b}" width="{c - a}" height="{d - b}" fill="#fff" stroke="{col}" stroke-width="3"{dash}/>')
    for r in model["rooms"]:
        x, y, w, h = boxes[r["id"]]
        doubt = r.get("doubt", [])
        col = "#c00" if doubt else "#222"
        rows = [r.get("label", r["id"]), " x ".join(f"{r[k]}{'?' if k in doubt else ''}" for k in ("w", "h"))]
        if r.get("height"):
            rows.append(f"H {r['height']}")
        size = min(17, w / 6.5)
        for i, row in enumerate(rows):
            s.append(f'<text x="{x + w / 2}" y="{y + h / 2 + (i - 0.7) * size * 1.25}" text-anchor="middle" '
                     f'font-size="{size:.1f}" fill="{col if i == 1 else "#222"}">{escape(str(row))}</text>')
    return "\n".join(s + ["</svg>"])


def dxf(model, boxes):
    walls, ops = shapes(model, boxes)
    e = []

    def line(layer, a, b, c, d):
        e.append(f"0\nLINE\n8\n{layer}\n10\n{a}\n20\n{-b}\n30\n0\n11\n{c}\n21\n{-d}\n31\n0")

    def rect(layer, a, b, c, d):
        line(layer, a, b, c, b), line(layer, c, b, c, d), line(layer, c, d, a, d), line(layer, a, d, a, b)

    for seg in outline(walls):
        line("SKETCH_WALL_OUTER", *seg)
    for r in model["rooms"]:
        x, y, w, h = boxes[r["id"]]
        rect("SKETCH_ROOM", x, y, x + w, y + h)
        text = f"{r['id']} {r['w']}x{r['h']}".encode("ascii", "replace").decode()
        e.append(f"0\nTEXT\n8\nSKETCH_TEXT\n10\n{x + 15}\n20\n{-(y + h / 2)}\n30\n0\n40\n15\n1\n{text}")
    for o, box in ops:
        rect("SKETCH_DOOR" if o["type"] == "door" else "SKETCH_WINDOW", *box)
    return "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n" + "\n".join(e) + "\n0\nENDSEC\n0\nEOF\n"


def name_openings(model):
    """Give each opening without an id the id room.side.number, for example bed.N.1."""
    count = {}
    for o in model.get("openings", []):
        wall = f"{o['room']}.{o['side']}"
        count[wall] = count.get(wall, 0) + 1
        o.setdefault("id", f"{wall}.{count[wall]}")


def merge(model, final):
    """The model with the values of the drawn plan. Only the values named in `final` change."""
    new = copy.deepcopy(model)
    rooms = {r["id"]: r for r in new["rooms"]}
    openings = {o["id"]: o for o in new.get("openings", []) if o.get("id")}
    for group, known in (("rooms", rooms), ("openings", openings)):
        for key, values in final.get(group, {}).items():
            if key not in known:
                raise ValueError(f"{group}: {key} is in the final plan file, but not in the sketch model")
            for k, v in values.items():
                if k == "place":
                    known[key].setdefault("place", {}).update(v)
                elif k not in ("why", "cause"):
                    known[key][k] = v
    gone = set(final.get("remove", []))
    if gone - set(rooms) - set(openings):
        raise ValueError(f"remove: not in the sketch model: {sorted(gone - set(rooms) - set(openings))}")
    new["rooms"] = [r for r in new["rooms"] if r["id"] not in gone]
    new["openings"] = [o for o in new.get("openings", []) if o["id"] not in gone and o["room"] not in gone]
    if "outer_wall" in final:
        new["outer_wall"] = final["outer_wall"]
    return new


def compare(model, final):
    """One line for each value that the final plan file names."""
    out = []
    for group in ("rooms", "openings"):
        known = {x["id"]: x for x in model.get(group, []) if x.get("id")}
        for key, values in final.get(group, {}).items():
            for k, v in values.items():
                old = known[key].get(k)
                if k in ("place", "why", "cause"):
                    continue
                both = all(isinstance(n, (int, float)) for n in (old, v))
                diff = round(v - old, 1) if both else None
                out.append({"item": key, "value": k, "sketch": old, "final": v, "difference": diff,
                            "cause": values.get("cause", "") if diff is None or abs(diff) > model.get("tolerance", 3) else "",
                            "why": values.get("why", "")})
    return out


def compare_svg(model, boxes, after, final_boxes):
    """The sketch drawing with the rooms and openings of the final plan on top, in red."""
    top = []
    for x, y, w, h in final_boxes.values():
        top.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#d11" stroke-width="4"/>')
    for _, (a, b, c, d) in shapes(after, final_boxes)[1]:
        top.append(f'<rect x="{a}" y="{b}" width="{c - a}" height="{d - b}" fill="none" stroke="#d11" stroke-width="2.5"/>')
    return svg(model, boxes, extra=list(final_boxes.values())).replace("</svg>", "\n".join(top + ["</svg>"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", type=pathlib.Path)
    ap.add_argument("-o", "--out", type=pathlib.Path, required=True, help="output folder")
    ap.add_argument("--final", type=pathlib.Path, help="values of the drawn plan (see final.example.json)")
    a = ap.parse_args(argv)
    model = json.loads(a.model.read_text(encoding="utf-8"))
    name_openings(model)
    boxes = place(model)
    found = check(model, boxes)
    a.out.mkdir(parents=True, exist_ok=True)
    stem = a.model.stem
    (a.out / f"{stem}.svg").write_text(svg(model, boxes), encoding="utf-8")
    (a.out / f"{stem}.dxf").write_text(dxf(model, boxes), encoding="ascii")
    (a.out / f"{stem}.checks.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.final:
        final = json.loads(a.final.read_text(encoding="utf-8"))
        after = merge(model, final)
        rows = compare(model, final)
        (a.out / f"{stem}.compare.svg").write_text(compare_svg(model, boxes, after, place(after)), encoding="utf-8")
        (a.out / f"{stem}.compare.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        for r in rows:
            print(f"[final] {r['item']}.{r['value']}: {r['sketch']} -> {r['final']}"
                  + (f" ({r['difference']:+})" if r["difference"] else "") + (f" {r['cause']}" if r["cause"] else ""))
    for f in found:
        print(f"[{f['level']}] {f['kind']}: {f['text']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
