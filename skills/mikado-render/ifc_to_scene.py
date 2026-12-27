#!/usr/bin/env python3
"""Convert an Archicad IFC export to scene.glb + scene.json for render.py, and check that nothing got lost.

An IFC translator can silently drop elements (walls made of an air-type material, for example).
So give the counts that Archicad reports: --expect Wall=147 Window=21 Door=17
A difference stops the conversion (exit code 2). Needs: pip install ifcopenshell numpy
"""
import argparse, collections, json, multiprocessing, os, sys

import ifcopenshell
import ifcopenshell.geom
import numpy as np

SKIP = ("IfcSpace", "IfcOpeningElement", "IfcAnnotation", "IfcGrid")
TERRAIN = ("IfcSite", "IfcGeographicElement")


def host_of(e):
    """A layer of a composite wall or roof is an IfcBuildingElementPart: return the wall or roof."""
    while e.is_a("IfcBuildingElementPart") and getattr(e, "Decomposes", None):
        e = e.Decomposes[0].RelatingObject
    return e


def surface_names(f):
    names = {}
    for s in f.by_type("IfcSurfaceStyle"):
        for r in s.Styles or ():
            names[r.id()] = s.Name
    return names


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ifc")
    p.add_argument("--out", required=True, help="output folder, outside any repository")
    p.add_argument("--box", help="x0,y0,x1,y1 in metres: keep only elements whose centre is inside (terrain is always kept)")
    p.add_argument("--expect", nargs="*", default=[], metavar="TYPE=N", help="counts from Archicad for the same scope")
    p.add_argument("--accept-missing", action="store_true", help="convert although counts differ; say so in the answer")
    a = p.parse_args()
    f = ifcopenshell.open(a.ifc)
    os.makedirs(a.out, exist_ok=True)

    bad = []
    for item in a.expect:
        kind, n = item.split("=")
        found = len(f.by_type("Ifc" + kind))
        print(f"{kind}: Archicad {n}, IFC {found}", "OK" if found == int(n) else "DIFFERENT")
        if found != int(n):
            bad.append(kind)
    if not a.expect:
        print("WARNING: no --expect counts given, so lost elements would not be noticed.")
    if bad and not a.accept_missing:
        print("STOP: the export is not complete. Export again with another translator, see SKILL.md step 2.")
        return 2

    names = surface_names(f)
    s = ifcopenshell.geom.settings()
    s.set("use-world-coords", True)
    elements, materials, tris = {}, {}, {}
    it = ifcopenshell.geom.iterator(s, f, multiprocessing.cpu_count(), exclude=[t for t in SKIP if f.by_type(t)] or None)
    if not it.initialize():
        print("STOP: no geometry in this file.")
        return 2
    while True:
        sh = it.get()
        v = np.array(sh.geometry.verts).reshape(-1, 3)
        if len(v):
            e = f.by_id(sh.id)
            h = host_of(e)
            elements[e.GlobalId] = {"type": h.is_a(), "name": h.Name or "", "part": e.Name if h != e else None,
                                    "host": h.GlobalId, "min": v.min(0).round(3).tolist(), "max": v.max(0).round(3).tolist()}
            for m in sh.geometry.materials:
                t = m.transparency
                sid = m.name.rsplit("-", 1)[-1]
                materials[m.name] = {"surface": names.get(int(sid)) if sid.isdigit() else m.name,
                                     "color": [round(c, 4) for c in (m.diffuse.r(), m.diffuse.g(), m.diffuse.b())],
                                     "transparency": 0 if t != t else round(t, 3)}
        if not it.next():
            break

    drawn = {e["host"] for e in elements.values()} | set(elements)
    empty = [w for w in f.by_type("IfcWall") if w.GlobalId not in drawn]
    if empty:
        print(f"WARNING: {len(empty)} walls have no geometry:", ", ".join(sorted({w.Name or w.GlobalId for w in empty}))[:300])
    if a.box:
        x0, y0, x1, y1 = map(float, a.box.split(","))
        inside = lambda e: x0 <= (e["min"][0] + e["max"][0]) / 2 <= x1 and y0 <= (e["min"][1] + e["max"][1]) / 2 <= y1
        elements = {g: e for g, e in elements.items() if e["type"] in TERRAIN or inside(e)}
    if not elements:
        print("STOP: nothing is left inside --box.")
        return 2

    s = ifcopenshell.geom.settings()
    for k, v in (("use-world-coords", False), ("apply-default-materials", True)):
        s.set(k, v)
    ser = ifcopenshell.geom.serializer_settings() if hasattr(ifcopenshell.geom, "serializer_settings") else s
    ser.set("y-up", True)
    ser.set("use-element-guids", True)
    glb = os.path.join(a.out, "scene.glb")
    out = ifcopenshell.geom.serializers.gltf(glb, s) if ser is s else ifcopenshell.geom.serializers.gltf(glb, s, ser)
    out.setFile(f)
    out.setUnitNameAndMagnitude("METER", 1.0)
    out.writeHeader()
    it = ifcopenshell.geom.iterator(s, f, multiprocessing.cpu_count(), include=[f.by_guid(g) for g in elements])
    it.initialize()
    while True:
        out.write(it.get())
        if not it.next():
            break
    out.finalize()
    json.dump({"elements": elements, "materials": materials}, open(os.path.join(a.out, "scene.json"), "w", encoding="utf-8"), ensure_ascii=False)

    kinds = collections.Counter(e["type"] for e in elements.values())
    body = [e for e in elements.values() if e["type"] not in TERRAIN]
    print(len(elements), "elements:", dict(kinds.most_common()))
    if body:
        print("Building box:", [min(e["min"][i] for e in body) for i in range(3)], "to", [max(e["max"][i] for e in body) for i in range(3)])
    print("Terrain:", "yes" if any(k in TERRAIN for k in kinds) else "NO (render.py will use a flat plane)")
    print("Surfaces:", ", ".join(sorted({str(m["surface"]) for m in materials.values()})))
    return 0


if __name__ == "__main__":
    sys.exit(main())
