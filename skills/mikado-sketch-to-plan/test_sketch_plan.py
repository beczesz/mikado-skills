#!/usr/bin/env python3
"""Tests on an invented house. Run: python3 -B test_sketch_plan.py"""
import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest
import xml.dom.minidom

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sketch_plan as sp


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def found(model, kind, level=None):
    sp.name_openings(model)
    return [f["text"] for f in sp.check(model, sp.place(model)) if f["kind"] == kind and level in (None, f["level"])]


class Example(unittest.TestCase):
    def setUp(self):
        self.m = load("model.example.json")

    def test_no_problem_in_the_example(self):
        sp.name_openings(self.m)
        self.assertEqual([f for f in sp.check(self.m, sp.place(self.m)) if f["level"] == "problem"], [])

    def test_place(self):
        b = sp.place(self.m)
        self.assertEqual(b["bed"], (435, 0, 360, 330))
        self.assertEqual(b["bath"], (435, 345, 210, 165))

    def test_place_end_and_shift(self):
        self.m["rooms"][1]["place"].update(align="end", shift=-10)
        self.assertEqual(sp.place(self.m)["bed"][1], 510 - 330 - 10)

    def test_place_errors(self):
        for change in ({"w": 0}, {"id": "living"}, {"place": {"side": "right", "of": "nowhere"}}, {"place": {"side": "up", "of": "living"}}):
            m = load("model.example.json")
            m["rooms"][1].update(change)
            with self.assertRaises(ValueError):
                sp.place(m)

    def test_chain_that_does_not_close(self):
        self.m["chains"][0]["parts"][0] = 300
        self.assertIn("difference -30", found(self.m, "chain", "problem")[0])
        self.m["chains"][0]["soft"] = True
        self.assertEqual(found(self.m, "chain", "problem"), [])
        self.assertEqual(len(found(self.m, "chain", "ask")), 1)

    def test_opening_higher_than_the_room(self):
        self.m["openings"][0]["height"] = 300
        self.assertEqual(len(found(self.m, "height", "problem")), 1)

    def test_opening_outside_the_wall(self):
        self.m["openings"][0]["offset"] = 300
        self.assertEqual(len(found(self.m, "fit", "problem")), 1)

    def test_openings_and_rooms_that_overlap(self):
        self.m["openings"].append({"type": "door", "room": "living", "side": "S", "offset": 200, "width": 90})
        self.m["rooms"][2]["place"]["gap"] = -40
        self.assertEqual(len(found(self.m, "overlap", "problem")), 3)  # window and door, bed and bath, bed and hall

    def test_offset_from_the_other_end(self):
        o = {"side": "N", "offset": 100, "from": "end", "width": 120}
        self.assertEqual(sp.span(o, (0, 0, 360, 330)), (140, 260, 360))

    def test_proportion_only_asks_and_uses_one_scale_per_axis(self):
        self.assertEqual(found(self.m, "proportion"), [])
        for r in self.m["rooms"]:  # a sketch stretched in one direction is not an error
            if "drawn" in r:
                r["drawn"]["h"] *= 3
        self.assertEqual(found(self.m, "proportion"), [])
        self.m["rooms"][1]["w"] = 160
        self.assertEqual(len(found(self.m, "proportion", "ask")), 1)
        self.assertEqual(found(self.m, "proportion", "problem"), [])


class Final(unittest.TestCase):
    def setUp(self):
        self.m, self.f = load("model.example.json"), load("final.example.json")
        sp.name_openings(self.m)

    def test_compare(self):
        rows = {(r["item"], r["value"]): r for r in sp.compare(self.m, self.f)}
        self.assertEqual(rows["bed", "h"]["difference"], 15)
        self.assertEqual(rows["bed", "h"]["cause"], "undecided")
        self.assertEqual(rows["living", "w"]["cause"], "")

    def test_merge_leaves_the_sketch_alone(self):
        before = json.dumps(self.m)
        self.assertEqual(sp.merge(self.m, self.f)["rooms"][1]["h"], 345)
        self.assertEqual(json.dumps(self.m), before)

    def test_remove(self):
        new = sp.merge(self.m, {"remove": ["bed-door", "hall"]})
        self.assertNotIn("hall", [r["id"] for r in new["rooms"]])
        self.assertNotIn("bed-door", [o["id"] for o in new["openings"]])

    def test_unknown_names_stop(self):
        for f in ({"rooms": {"attic": {"w": 1}}}, {"openings": {"x": {"width": 1}}}, {"remove": ["x"]}):
            with self.assertRaises(ValueError):
                sp.merge(self.m, f)

    def test_automatic_opening_id(self):
        for o in self.m["openings"]:
            del o["id"]
        sp.name_openings(self.m)
        self.assertEqual([o["id"] for o in self.m["openings"]], ["living.S.1", "bed.N.1", "bed.W.1", "bath.E.1"])


class Files(unittest.TestCase):
    def test_all_outputs(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            sp.main([str(HERE / "model.example.json"), "-o", d, "--final", str(HERE / "final.example.json")])
            d = pathlib.Path(d)
            for name in ("model.example.svg", "model.example.compare.svg"):
                xml.dom.minidom.parse(str(d / name))
            text = (d / "model.example.dxf").read_text(encoding="ascii")
            self.assertTrue(text.endswith("0\nEOF\n"))
            pairs = text.splitlines()
            self.assertEqual(len(pairs) % 2, 0)
            self.assertTrue(all(c.strip().isdigit() for c in pairs[::2]))
            self.assertIn("living 420x510", text)
            self.assertEqual(json.loads((d / "model.example.compare.json").read_text())[0]["item"], "living")

    def test_names_are_escaped(self):
        m = load("model.example.json")
        m["name"], m["rooms"][0]["label"] = "A & B <x>", "<b>"
        xml.dom.minidom.parseString(sp.svg(m, sp.place(m)))


if __name__ == "__main__":
    unittest.main()
