"""Tests with an invented house: 10 x 8 m outside, 0.30 m walls, two rooms, a door and a sloped roof."""
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

import ifcopenshell
import ifcopenshell.guid

import area_calc as A

T, H = 0.30, 3.0


def wall(name, b, e, flipped=False, out=0.0, t=T):
    return {"guid": str(uuid.uuid4()).upper(), "id": name, "story": 0, "geometryType": "Straight", "zCoordinate": 0.0,
            "height": H, "begThickness": t, "endThickness": t, "flipped": flipped, "offsetFromOutside": out,
            "begCoordinate": {"x": b[0], "y": b[1]}, "endCoordinate": {"x": e[0], "y": e[1]}}


def house(line="outside"):
    """Clockwise walls: the outside face is on the left. `inside` puts the reference line on the inner face."""
    i = 0 if line == "outside" else T
    c = [(i, i), (i, 8 - i), (10 - i, 8 - i), (10 - i, i)]
    ws = [wall("W%d" % n, c[n], c[(n + 1) % 4], out=i) for n in range(4)]
    ws.append(wall("INNER", (6, 0.3), (6, 7.7), t=0.2))  # body x 6.0-6.2
    zones = [{"guid": "Z1", "story": 0, "numberStr": "01", "name": "Camera", "holes": [],
              "polygonOutline": [{"x": x, "y": y} for x, y in
                                 ((.3, .3), (6, .3), (6, 3), (6.2, 3), (6.2, 4), (6, 4), (6, 7.7), (.3, 7.7))]},
             {"guid": "Z0", "story": 0, "numberStr": "02", "name": "Zero", "holes": [], "polygonOutline": []}]
    return {"stories": [{"index": 0, "name": "Parter", "level": 0.0}], "walls": ws, "zones": zones}


def make_ifc(snap, path, leave_out=(), grow=0.0):
    f = ifcopenshell.file(schema="IFC4")
    P = lambda *c: f.createIfcCartesianPoint([float(x) for x in c])
    place = f.createIfcAxis2Placement3D(P(0, 0, 0))
    ctx = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1e-5, place)
    unit = f.createIfcUnitAssignment([f.createIfcSIUnit(None, "LENGTHUNIT", None, "METRE")])
    f.createIfcProject(ifcopenshell.guid.new(), None, "T", None, None, None, None, [ctx], unit)

    def add(cls, guid, name, solid, kind):
        shape = f.createIfcProductDefinitionShape(None, None, [f.createIfcShapeRepresentation(ctx, "Body", kind, [solid])])
        return f.create_entity(cls, GlobalId=guid, Name=name, ObjectPlacement=f.createIfcLocalPlacement(None, place), Representation=shape)

    def prism(pts, z, h):
        ring = f.createIfcPolyline([P(*p) for p in pts + pts[:1]])
        return f.createIfcExtrudedAreaSolid(f.createIfcArbitraryClosedProfileDef("AREA", None, ring),
                                            f.createIfcAxis2Placement3D(P(0, 0, z)), f.createIfcDirection([0., 0., 1.]), h)

    polys = [A.wall_polygon(w) for w in snap["walls"]]
    full = A.outline(polys + A.corner_pieces(polys), 0.001)[0].buffer(grow, join_style=2)
    ring = full.difference(full.buffer(-T - grow, join_style=2))
    for w, p in zip(snap["walls"], polys):
        if w["id"] in leave_out:
            continue
        # Archicad exports walls trimmed to each other: take the wall with its share of the corner
        body = p if w["id"] == "INNER" else p.buffer(T, join_style=2).intersection(ring).intersection(
            p.buffer(T + grow, join_style=2))
        body = A.pieces(body.convex_hull if w["id"] == "INNER" else p.union(body.intersection(p.envelope.buffer(T, join_style=2))))[0]
        e = add("IfcWall", ifcopenshell.guid.compress(w["guid"].replace("-", "").lower()), w["id"],
                prism([tuple(map(float, c)) for c in list(body.exterior.coords)[:-1]], 0.0, H), "SweptSolid")
        if w["id"] == "INNER":  # a door that must not reduce the wall in the check
            o = add("IfcOpeningElement", ifcopenshell.guid.new(), "door", prism([(5.9, 3.), (6.3, 3.), (6.3, 4.), (5.9, 4.)], 0.0, 2.1), "SweptSolid")
            f.createIfcRelVoidsElement(ifcopenshell.guid.new(), None, None, None, e, o)
    # roof rising from 1.0 m at y=0 to 5.0 m at y=8: 1.80 m is reached at y=1.6
    pts = [P(-1, 0, 1), P(11, 0, 1), P(11, 8, 5), P(-1, 8, 5)]
    roof = f.createIfcShellBasedSurfaceModel([f.createIfcOpenShell([f.createIfcFace([f.createIfcFaceOuterBound(f.createIfcPolyLoop(pts), True)])])])
    add("IfcRoof", ifcopenshell.guid.new(), "roof", roof, "SurfaceModel")
    f.write(str(path))


CFG = {"plot": {"area": 800, "source": "test"},
       "levels": [{"name": "Parter", "state": "proposed", "story": 0, "region": [-1, -1, 11, 9], "cut_z": 1.0,
                   "ac": True, "floor_z": 0.0, "heights": [1.8]}]}


class Tests(unittest.TestCase):
    def run_case(self, snap=None, cfg=CFG, **ifc):
        snap = snap or house()
        with tempfile.TemporaryDirectory() as d:
            make_ifc(snap, Path(d) / "a.ifc", **ifc)
            return A.measure(snap, A.read_ifc(Path(d) / "a.ifc"), cfg)

    def test_outline_both_ways(self):
        for line in ("outside", "inside"):
            r = self.run_case(house(line))
            p = r["levels"][0]["parts"][0]
            self.assertAlmostEqual(p["archicad"], 80, 1, line)
            self.assertAlmostEqual(p["ifc"], 80, 1, line)
            self.assertTrue(p["ok"])
            self.assertEqual(r["ifc_walls"]["missing"], 0)

    def test_threshold_is_removed(self):
        room = self.run_case()["levels"][0]["rooms"][0]
        self.assertAlmostEqual(room["zone"], 5.7 * 7.4 + 0.2, 1)
        self.assertAlmostEqual(room["without_thresholds"], 5.7 * 7.4, 1)

    def test_height(self):
        room = self.run_case()["levels"][0]["rooms"][0]
        self.assertAlmostEqual(room["height"]["1.80"], room["zone"] - 5.7 * 1.3, delta=0.4)

    def test_missing_wall_is_found(self):
        r = self.run_case(leave_out=("W1",))
        self.assertEqual(r["ifc_walls"]["missing"], 1)
        self.assertFalse(r["levels"][0]["parts"][0]["ok"])
        self.assertTrue(any("W1" in w for w in r["warnings"]))

    def test_different_ifc_is_found(self):
        self.assertFalse(self.run_case(grow=0.1)["levels"][0]["parts"][0]["ok"])

    def test_parts_deduction_and_ratios(self):
        cfg = {"plot": CFG["plot"], "levels": [dict(CFG["levels"][0], parts=[
            {"name": "A", "region": [-1, -1, 5, 9]}, {"name": "B", "region": [5, -1, 11, 9], "ad": False}],
            deduct=[{"what": "x", "area": 5, "why": "test"}])]}
        t = self.run_case(cfg=cfg)["totals"]["proposed"]
        self.assertAlmostEqual(t["ac"], 80, 1)
        self.assertAlmostEqual(t["ad"], 35, 1)
        self.assertAlmostEqual(t["pot"], 10, 1)

    def test_unknown_area_leaves_ratios_open(self):
        cfg = dict(CFG, other=[{"name": "Garaj", "state": "proposed", "ac": None, "ad": None, "source": "-"}])
        r = self.run_case(cfg=cfg)
        self.assertNotIn("pot", r["totals"]["proposed"])
        text = A.report(r, cfg)
        self.assertIn("[DE COMPLETAT]", text)
        self.assertIn("lipsesc: Garaj", text)

    def test_zero_zone_warning(self):
        self.assertTrue(any("nulla" in w for w in self.run_case()["warnings"]))

    def test_only_reading_commands(self):
        self.assertTrue(all(n.startswith("Get") for n in A.ALLOWED))
        with self.assertRaises(ValueError):
            A.tapir(1, "SaveProject")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
