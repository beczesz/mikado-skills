#!/usr/bin/env python3
"""Areas of an Archicad model, measured twice: from the Archicad wall data and from the exported IFC.

read   read walls, zones and storeys from the open project (read-only commands)
plan   draw one SVG per storey, to choose the regions
check  measure both ways, compare, write areas.json and report.md
"""
import argparse
import json
import math
import multiprocessing
import sys
import urllib.request
from pathlib import Path

ALLOWED = {"GetProjectInfo", "GetStories", "GetElementsByType", "GetDetailsOfElements"}
WALLS = ("IfcWall", "IfcWallStandardCase")
COVERS = ("IfcRoof", "IfcSlab")
TOL_M2, TOL_PCT = 0.20, 0.5
STATES = {"existing": "Existent", "proposed": "Propus"}


def die(text):
    sys.exit("HIBA: " + text)


# ---------- Archicad, read only ----------

def tapir(port, name, params=None):
    if name not in ALLOWED:
        raise ValueError(name + " is not on the read-only list")
    body = {"command": "API.ExecuteAddOnCommand", "parameters": {
        "addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": name},
        "addOnCommandParameters": params or {}}}
    req = urllib.request.Request("http://127.0.0.1:%d" % port, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        answer = json.load(urllib.request.urlopen(req, timeout=60))
    except OSError as e:
        die("az Archicad nem válaszol (%s). Nyitva van, és nincs nyitott párbeszédablak?" % e)
    if not answer.get("succeeded"):
        die("%s: %s" % (name, answer.get("error")))
    return answer["result"]["addOnCommandResponse"]


def read(port):
    info = tapir(port, "GetProjectInfo")
    path = str(info.get("projectPath") or info.get("projectLocation") or "")
    if "/original/" in path.replace("\\", "/").lower():
        die("ez az érintetlen eredeti projekt. Nyisd meg a másolatát.")
    snap = {"stories": tapir(port, "GetStories")["stories"], "walls": [], "zones": []}
    for kind, key in (("Wall", "walls"), ("Zone", "zones")):
        els = tapir(port, "GetElementsByType", {"elementType": kind}).get("elements", [])
        for n in range(0, len(els), 200):
            part = els[n:n + 200]
            details = tapir(port, "GetDetailsOfElements", {"elements": part})["detailsOfElements"]
            for el, d in zip(part, details):
                if "details" in d:
                    snap[key].append({"guid": el["elementId"]["guid"], "id": d.get("id"),
                                      "story": d["floorIndex"], **d["details"]})
    if not snap["walls"]:
        die("nem jött fal. Legyen az alaprajz elöl az Archicadben.")
    return snap


# ---------- geometry ----------

def shp():
    try:
        import shapely.geometry as g
        import shapely.ops as o
    except ImportError:
        die("hiányzik a shapely. Telepítés: pip install ifcopenshell shapely numpy")
    return g, o


def pieces(geom):
    return [p for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon" and not p.is_empty]


def wall_polygon(w):
    """Plan outline of a straight wall. The outside face is on the left of an unflipped wall."""
    g, _ = shp()
    b, e = w["begCoordinate"], w["endCoordinate"]
    length = math.hypot(e["x"] - b["x"], e["y"] - b["y"])
    if length < 1e-6:
        return None
    ux, uy = (e["x"] - b["x"]) / length, (e["y"] - b["y"]) / length
    side = -1 if w.get("flipped") else 1
    nx, ny = uy * side, -ux * side  # from the outside face to the inside face
    out = w.get("offsetFromOutside") or 0
    t1, t2 = w["begThickness"], w["endThickness"]
    return g.Polygon([(b["x"] - nx * out, b["y"] - ny * out), (e["x"] - nx * out, e["y"] - ny * out),
                      (e["x"] + nx * (t2 - out), e["y"] + ny * (t2 - out)),
                      (b["x"] + nx * (t1 - out), b["y"] + ny * (t1 - out))])


def corner_pieces(polys, tol=0.02):
    """Fill the corner where two walls meet at the ends of their reference lines.

    `wall_polygon` gives begin, end, end across, begin across. Archicad trims the walls to each other;
    their raw outlines leave a notch when the reference line is on the inner side.
    """
    g, _ = shp()
    ends = []
    for p in polys:
        q = list(p.exterior.coords)[:4]
        for face, along in (((q[0], q[3]), (q[1], q[2])), ((q[1], q[2]), (q[0], q[3]))):
            ends.append((face, (face[0][0] - along[0][0], face[0][1] - along[0][1])))
    out = []
    for n, (f1, d1) in enumerate(ends):
        for f2, d2 in ends[n + 1:]:
            for a in (0, 1):
                for b in (0, 1):
                    if math.dist(f1[a], f2[b]) > tol:
                        continue
                    p1, p2 = f1[1 - a], f2[1 - b]
                    det = d1[0] * d2[1] - d1[1] * d2[0]
                    if abs(det) < 0.2 * math.hypot(*d1) * math.hypot(*d2):
                        continue
                    t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / det
                    tip = (p1[0] + d1[0] * t, p1[1] + d1[1] * t)
                    if math.dist(tip, f1[a]) < 3 * max(math.dist(*f1), math.dist(*f2)):
                        out.append(g.MultiPoint([f1[a], p1, tip, p2]).convex_hull)
    return [c for c in out if c.geom_type == "Polygon"]


def zone_polygon(z):
    g, _ = shp()
    pts = [(q["x"], q["y"]) for q in z.get("polygonOutline", [])]
    if len(pts) < 3:
        return g.Polygon()
    holes = [[(q["x"], q["y"]) for q in h.get("polygonOutline", h.get("polygonCoordinates", []))]
             for h in z.get("holes", []) if isinstance(h, dict)]
    return g.Polygon(pts, [h for h in holes if len(h) > 2]).buffer(0)


def region(r):
    g, _ = shp()
    return g.box(*r) if len(r) == 4 and not isinstance(r[0], list) else g.Polygon(r)


def outline(polys, gap, narrow=0):
    """Join the walls, close small gaps, fill the rooms, drop projections narrower than `narrow`.

    Returns (outer shape, is the ring closed)."""
    g, o = shp()
    u = o.unary_union(polys).buffer(gap, join_style=2).buffer(-gap, join_style=2)
    ps = pieces(u)
    full = o.unary_union([g.Polygon(p.exterior) for p in ps])
    if narrow:
        full = full.buffer(-narrow / 2, join_style=2).buffer(narrow / 2, join_style=2)
    return full, any(
        g.Polygon(h).area > 1 for p in ps for h in p.interiors)


def cut(verts, faces, z):
    """Horizontal section of a triangle mesh, as a filled shape."""
    g, o = shp()
    d = verts[:, 2] - z
    d[abs(d) < 1e-7] = 1e-7
    lines = []
    for tri in faces:
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            a, b = tri[i], tri[j]
            if d[a] * d[b] < 0:
                q = verts[a] + (verts[b] - verts[a]) * d[a] / (d[a] - d[b])
                pts.append((round(q[0], 5), round(q[1], 5)))
        if len(pts) == 2 and pts[0] != pts[1]:
            lines.append(g.LineString(pts))
    return o.unary_union([g.Polygon(p.exterior) for p in o.polygonize(o.unary_union(lines))]) if lines else None


# ---------- IFC ----------

def norm(guid):
    return guid.upper().replace("-", "").strip("{}")


def read_ifc(path):
    """Meshes with the openings left filled: {wall guid: [(verts, faces)]}, [(verts, faces)] of roofs and slabs."""
    try:
        import ifcopenshell
        import ifcopenshell.geom
        import ifcopenshell.guid
        import numpy as np
    except ImportError:
        die("hiányzik az ifcopenshell. Telepítés: pip install ifcopenshell shapely numpy")
    f = ifcopenshell.open(str(path))

    def owner(e):
        while e is not None and e.is_a() not in WALLS + COVERS:
            rel = getattr(e, "Decomposes", None)
            e = rel[0].RelatingObject if rel else None
        return e

    todo = [e for e in f.by_type("IfcProduct")
            if e.Representation and (e.is_a() in WALLS + COVERS or e.is_a("IfcBuildingElementPart")) and owner(e)]
    walls, covers = {}, []
    listed = {norm(ifcopenshell.guid.expand(e.GlobalId)) for c in WALLS for e in f.by_type(c)}
    if not todo:
        return listed, walls, covers
    s = ifcopenshell.geom.settings()
    s.set("use-world-coords", True)
    s.set("disable-opening-subtractions", True)
    it = ifcopenshell.geom.iterator(s, f, multiprocessing.cpu_count(), include=todo)
    if not it.initialize():
        die("az IFC geometriája nem olvasható.")
    while True:
        sh = it.get()
        mesh = (np.array(sh.geometry.verts).reshape(-1, 3), np.array(sh.geometry.faces).reshape(-1, 3))
        o = owner(f.by_id(sh.id))
        if o.is_a() in WALLS:
            walls.setdefault(norm(ifcopenshell.guid.expand(o.GlobalId)), []).append(mesh)
        else:
            covers.append(mesh)
        if not it.next():
            break
    return listed, walls, covers


def high_area(poly, floor_z, covers, limits, step=0.05, skip=0.35):
    """Area under a roof or slab at least `limit` above the floor. Points with nothing above are counted apart."""
    import numpy as np
    from shapely import contains_xy
    x0, y0, x1, y1 = poly.bounds
    gx, gy = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
    inside = contains_xy(poly, gx, gy)
    gx, gy = gx[inside], gy[inside]
    if not len(gx):
        return {}
    low = np.full(len(gx), np.inf)
    for verts, faces in covers:
        t = verts[faces]
        near = (t[:, :, 0].max(1) > x0) & (t[:, :, 0].min(1) < x1) & (t[:, :, 1].max(1) > y0) & (t[:, :, 1].min(1) < y1)
        for a, b, c in t[near]:
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9:
                continue
            u = ((gx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (gy - a[1])) / det
            v = ((b[0] - a[0]) * (gy - a[1]) - (gx - a[0]) * (b[1] - a[1])) / det
            h = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]) - floor_z
            hit = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (h > skip)
            low[hit] = np.minimum(low[hit], h[hit])
    share = poly.area / len(gx)
    known = np.isfinite(low)
    out = {"%.2f" % m: round(float(((low >= m) & known).sum() * share), 2) for m in limits}
    out["no_cover"] = round(float((~known).sum() * share), 2)
    return out


# ---------- the check ----------

def measure(snap, ifc, cfg):
    _, o = shp()
    listed, meshes, covers = ifc
    straight = [w for w in snap["walls"] if w.get("geometryType", "Straight") == "Straight"]
    out = {"levels": [], "warnings": []}
    warn = out["warnings"].append
    missing = [w for w in snap["walls"] if norm(w["guid"]) not in listed]
    empty = [w for w in snap["walls"] if norm(w["guid"]) in listed and norm(w["guid"]) not in meshes]
    out["ifc_walls"] = {"model": len(snap["walls"]), "missing": len(missing), "without_shape": len(empty)}
    narrow, tmin = cfg.get("drop_narrower", 0), cfg.get("min_thickness", 0.10)
    skip = [norm(x) for x in cfg.get("exclude", [])]
    for lv in cfg["levels"]:
        reg, z, name = region(lv["region"]), lv["cut_z"], lv["name"]
        gap = lv.get("gap", cfg.get("gap", 0.05))
        api, sec, lost = [], [], []
        for w in snap["walls"]:
            k = norm(w["guid"])
            if w["story"] != lv["story"] or any(k.startswith(x) for x in skip):
                continue
            if not w["zCoordinate"] < z < w["zCoordinate"] + w["height"] or w["begThickness"] < tmin:
                continue
            p = wall_polygon(w)
            if p is None or not p.intersects(reg):
                continue
            if w not in straight:
                warn("%s: a(z) %s fal nem egyenes, ezt a program nem méri." % (name, w["id"]))
                continue
            if abs(w.get("slantAlpha", math.pi / 2) - math.pi / 2) > 1e-3:
                warn("%s: a(z) %s fal dőlt, a két mérés eltérhet." % (name, w["id"]))
            api.append(p)
            cuts = [c for c in (cut(v.copy(), f, z) for v, f in meshes.get(k, [])) if c is not None]
            sec += cuts
            if not cuts:
                lost.append(w["id"])
        if not api:
            warn("%s: nincs fal ebben a régióban ezen a magasságon." % name)
            continue
        (a, closed), (b, closed_ifc) = outline(api + corner_pieces(api), gap, narrow), (
            outline(sec, gap, narrow) if sec else (region([0, 0, 0, 0]), False))
        if lost:
            warn("%s: %d fal hiányzik az IFC-metszetből: %s." % (name, len(lost), ", ".join(map(str, lost[:8]))))
        if not closed or not closed_ifc:
            warn("%s: a falak nem zárnak körbe helyiséget. Nézd meg az alaprajzon." % name)
        row = {"name": name, "state": lv["state"], "story": lv["story"], "parts": [], "rooms": [],
               "deduct": lv.get("deduct", [])}
        for part in lv.get("parts") or [{"name": name, "region": lv["region"]}]:
            r = region(part["region"])
            pa, pb = a.intersection(r).area, b.intersection(r).area
            row["parts"].append({"name": part["name"], "archicad": round(pa, 2), "ifc": round(pb, 2),
                                 "diff": round(pa - pb, 2), "ok": abs(pa - pb) <= max(TOL_M2, pa * TOL_PCT / 100),
                                 "ac": part.get("ac", lv.get("ac", False)), "ad": part.get("ad", lv.get("ad", True))})
        solid = o.unary_union(sec).buffer(0.004, join_style=2).buffer(-0.004, join_style=2) if sec else None
        zero = 0
        for zn in snap["zones"]:
            p = zone_polygon(zn)
            if zn["story"] != lv["story"]:
                continue
            if p.area < 0.05:
                zero += 1
                continue
            if not reg.contains(p.representative_point()):
                continue
            room = {"number": zn.get("numberStr"), "name": zn.get("name"), "zone": round(p.area, 2),
                    "without_thresholds": round(p.difference(solid).area if solid else p.area, 2)}
            if lv.get("heights"):
                room["height"] = high_area(p, lv["floor_z"], covers, lv["heights"])
            row["rooms"].append(room)
        if zero:
            warn("A(z) %d. szinten %d nulla területű zóna van a teljes modellben." % (lv["story"], zero))
        row["rooms"].sort(key=lambda q: (str(q["number"]), str(q["name"])))
        out["levels"].append(row)
    out["warnings"] = list(dict.fromkeys(out["warnings"]))
    out["totals"] = totals(out["levels"], cfg)
    return out


def totals(levels, cfg):
    res = {}
    for st in STATES:
        extra = [x for x in cfg.get("other", []) if x["state"] == st]
        ps = [p for lv in levels if lv["state"] == st for p in lv["parts"]]
        if not ps and not extra:
            continue
        cut_off = sum(d["area"] for lv in levels if lv["state"] == st for d in lv["deduct"])
        t = {"ac": sum(p["archicad"] for p in ps if p["ac"]) + sum(x.get("ac") or 0 for x in extra),
             "ad": sum(p["archicad"] for p in ps if p["ad"]) - cut_off + sum(x.get("ad") or 0 for x in extra),
             "open": [x["name"] for x in extra if x.get("ac") is None or x.get("ad") is None]}
        plot = (cfg.get("plot") or {}).get("area")
        if plot and not t["open"]:
            t["pot"], t["cut"] = t["ac"] / plot * 100, t["ad"] / plot
        res[st] = {k: round(v, 3) if isinstance(v, float) else v for k, v in t.items()}
    return res


def ro(v, digits=2):
    return "[DE COMPLETAT]" if v is None else ("%.*f" % (digits, v)).replace(".", ",")


def report(res, cfg):
    n = res["ifc_walls"]
    L = ["# Területszámítás", "", "A számokat az építész ellenőrzi. A program nem mondja ki, hogy a terv megfelel.", "",
         "## Két mérés összevetése", "",
         "Falak az Archicadben: %d. Ebből az IFC-ből hiányzik: %d, alak nélküli: %d." % (n["model"], n["missing"], n["without_shape"]), ""]
    if n["missing"] or n["without_shape"]:
        L += ["**Figyelem:** az IFC nem teljes. Exportáld újra a „General Parametric Export” fordítóval.", ""]
    L += ["| Szint | Rész | Archicad (m²) | IFC (m²) | Eltérés | |", "|---|---|---|---|---|---|"]
    for lv in res["levels"]:
        L += ["| %s | %s | %s | %s | %s | %s |" % (lv["name"], p["name"], ro(p["archicad"]), ro(p["ifc"]), ro(p["diff"]),
              "rendben" if p["ok"] else "**eltér**") for p in lv["parts"]]
    if res["warnings"]:
        L += ["", "## Figyelmeztetések", ""] + ["- " + w for w in res["warnings"]]
    L += ["", "## Tabel pentru memoriu", ""]
    for st, title in STATES.items():
        if st not in res["totals"]:
            continue
        t = res["totals"][st]
        L += ["### " + title, "", "| Indicator | Ac (mp) | Ad (mp) | Sursa |", "|---|---|---|---|"]
        for lv in [q for q in res["levels"] if q["state"] == st]:
            L += ["| %s | %s | %s | model |" % (p["name"], ro(p["archicad"]) if p["ac"] else "–",
                  ro(p["archicad"]) if p["ad"] else "–") for p in lv["parts"]]
            L += ["| Se scade: %s | – | -%s | %s |" % (d["what"], ro(d["area"]), d["why"]) for d in lv["deduct"]]
        for x in [q for q in cfg.get("other", []) if q["state"] == st]:
            L.append("| %s | %s | %s | %s |" % (x["name"], ro(x.get("ac")), ro(x.get("ad")), x["source"]))
        some = " (parțial, lipsesc: %s)" % ", ".join(t["open"]) if t["open"] else ""
        L.append("| **Total%s** | **%s** | **%s** | |" % (some, ro(t["ac"]), ro(t["ad"])))
        plot = cfg.get("plot") or {}
        L += ["", "S teren: %s mp (%s). POT = Ac / S teren × 100 = %s %%. CUT = Ad / S teren = %s." % (
            ro(plot.get("area")), plot.get("source", "[DE COMPLETAT]"), ro(t.get("pot")), ro(t.get("cut"))), ""]
    L += ["## Suprafețe utile", ""]
    for lv in res["levels"]:
        if not lv["rooms"]:
            continue
        hs = ["%.2f" % h for h in next(c for c in cfg["levels"] if c["name"] == lv["name"]).get("heights", [])]
        L += ["### %s (%s)" % (lv["name"], STATES[lv["state"]]), "",
              "| Nr. | Încăpere | Zona (mp) | Fără goluri de uși (mp) |" + "".join(" h ≥ %s m |" % h.replace(".", ",") for h in hs),
              "|---|---|---|---|" + "---|" * len(hs)]
        for r in lv["rooms"]:
            L.append("| %s | %s | %s | %s |" % (r["number"], r["name"], ro(r["zone"]), ro(r["without_thresholds"]))
                     + "".join(" %s |" % ro(r.get("height", {}).get(h)) for h in hs))
        L += ["| | **Total** | **%s** | **%s** |" % (ro(sum(r["zone"] for r in lv["rooms"])),
              ro(sum(r["without_thresholds"] for r in lv["rooms"]))) + " |" * len(hs), ""]
    return "\n".join(L) + "\n"


def plan(snap, story):
    ps = [(wall_polygon(w), w) for w in snap["walls"] if w["story"] == story]
    ps = [(p, w) for p, w in ps if p is not None]
    if not ps:
        return None
    x0, y0 = min(p.bounds[0] for p, _ in ps) - 2, min(p.bounds[1] for p, _ in ps) - 2
    x1, y1 = max(p.bounds[2] for p, _ in ps) + 2, max(p.bounds[3] for p, _ in ps) + 2
    k = 40
    pts = lambda c: " ".join("%.1f,%.1f" % ((x - x0) * k, (y1 - y) * k) for x, y in c)
    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><rect width="100%%" height="100%%" fill="white"/>'
         % ((x1 - x0) * k, (y1 - y0) * k)]
    for x in range(math.ceil(x0), math.floor(x1) + 1):
        s.append('<path d="M%.1f 0V%.0f" stroke="#ddd"/><text x="%.1f" y="12" font-size="11">%d</text>' % ((x - x0) * k, (y1 - y0) * k, (x - x0) * k, x))
    for y in range(math.ceil(y0), math.floor(y1) + 1):
        s.append('<path d="M0 %.1fH%.0f" stroke="#ddd"/><text x="2" y="%.1f" font-size="11">%d</text>' % ((y1 - y) * k, (x1 - x0) * k, (y1 - y) * k, y))
    for z in snap["zones"]:
        p = zone_polygon(z)
        if z["story"] == story and p.area > 0.05:
            c = p.representative_point()
            s.append('<polygon points="%s" fill="#cde8ff" stroke="#08c"/><text x="%.0f" y="%.0f" font-size="13">%s</text>'
                     % (pts(p.exterior.coords), (c.x - x0) * k, (y1 - c.y) * k, str(z.get("numberStr") or "").replace("<", "")))
    s += ['<polygon points="%s" fill="#444" fill-opacity=".55" stroke="black"><title>%s z %.2f h %.2f</title></polygon>'
          % (pts(p.exterior.coords), w["guid"][:8], w["zCoordinate"], w["height"]) for p, w in ps]
    return "".join(s) + "</svg>"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("read", "plan", "check"):
        p = sub.add_parser(name)
        p.add_argument("--out", required=True, type=Path)
        if name == "read":
            p.add_argument("--port", type=int, default=19723)
        if name == "check":
            p.add_argument("--ifc", required=True, type=Path)
            p.add_argument("--config", required=True, type=Path)
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.out.mkdir(parents=True, exist_ok=True)
    snap_file = a.out / "snapshot.json"
    if a.cmd == "read":
        snap = read(a.port)
        snap_file.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        print("%d fal, %d zóna, szintek: %s" % (len(snap["walls"]), len(snap["zones"]),
              ", ".join("%s = %s (%.2f)" % (s["index"], s.get("name", ""), s["level"]) for s in snap["stories"])))
        return
    if not snap_file.exists():
        die("előbb a read parancs kell.")
    snap = json.loads(snap_file.read_text(encoding="utf-8"))
    if a.cmd == "plan":
        for s in snap["stories"]:
            svg = plan(snap, s["index"])
            if svg:
                (a.out / ("plan_%d.svg" % s["index"])).write_text(svg, encoding="utf-8")
                print(a.out / ("plan_%d.svg" % s["index"]))
        return
    cfg = json.loads(a.config.read_text(encoding="utf-8"))
    res = measure(snap, read_ifc(a.ifc), cfg)
    (a.out / "areas.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.out / "report.md").write_text(report(res, cfg), encoding="utf-8")
    bad = [p for lv in res["levels"] for p in lv["parts"] if not p["ok"]]
    print("Kész: %s. Eltérő rész: %d. IFC-ből hiányzó fal: %d. Figyelmeztetés: %d." % (
        a.out / "report.md", len(bad), res["ifc_walls"]["missing"], len(res["warnings"])))
    if bad or res["ifc_walls"]["missing"] or res["ifc_walls"]["without_shape"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
