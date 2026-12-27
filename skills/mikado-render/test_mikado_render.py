#!/usr/bin/env python3
"""Tests on an invented house. Conversion: python3 -B test_mikado_render.py
With BLENDER=<program> and RENDER_ASSETS=<folder> set, it also renders a small picture."""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import get_assets
import ifcopenshell
import sample_house


def convert(*args):
    r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "ifc_to_scene.py"), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Assets(unittest.TestCase):
    """No network: the download is replaced by a small answer in memory."""

    def item(self, name="a.jpg", data=b"picture", url="https://dl.polyhaven.org/a.jpg"):
        return ("tex", name, url, len(data), hashlib.md5(b"picture").hexdigest()), data

    def run_get(self, item, data, d):
        with mock.patch.object(get_assets, "fetch", lambda url: io.BytesIO(data)):
            return get_assets.get(d, item)

    def test_checks_and_paths(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(self.run_get(*self.item(), d))
            self.assertTrue(os.path.exists(os.path.join(d, "tex", "a.jpg")))
            self.assertIn("checksum", self.run_get(*self.item("b.jpg", b"changed"), d))
            self.assertEqual(os.listdir(os.path.join(d, "tex")), ["a.jpg"])
            self.assertIn("refused", self.run_get(*self.item("../../evil.jpg"), d))
            self.assertIn("refused", self.run_get(*self.item("c.jpg", url="https://example.com/c.jpg"), d))


class Conversion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.ifc = os.path.join(self.d, "house.ifc")
        sample_house.build(self.ifc)
        self.addCleanup(self.tmp.cleanup)

    def test_complete_export_passes(self):
        code, text = convert(self.ifc, "--out", self.d, "--expect", "Wall=7", "Window=2", "Door=1")
        self.assertEqual(code, 0, text)
        info = read_json(os.path.join(self.d, "scene.json"))
        self.assertEqual(sum(e["type"] == "IfcWall" for e in info["elements"].values()), 7)
        self.assertIn("Roof Tiles - Red", {m["surface"] for m in info["materials"].values()})
        self.assertGreater(os.path.getsize(os.path.join(self.d, "scene.glb")), 1000)

    def test_lost_wall_stops_the_conversion(self):
        f = ifcopenshell.open(self.ifc)
        f.remove(f.by_type("IfcWall")[-1])
        f.write(self.ifc)
        out = os.path.join(self.d, "out")
        code, text = convert(self.ifc, "--out", out, "--expect", "Wall=7")
        self.assertEqual(code, 2, text)
        self.assertFalse(os.path.exists(os.path.join(out, "scene.glb")))
        self.assertEqual(convert(self.ifc, "--out", out, "--expect", "Wall=7", "--accept-missing")[0], 0)

    def test_wall_without_geometry_is_reported(self):
        f = ifcopenshell.open(self.ifc)
        f.by_type("IfcWall")[0].Representation = None
        f.write(self.ifc)
        self.assertIn("1 walls have no geometry", convert(self.ifc, "--out", self.d, "--expect", "Wall=7")[1])

    def test_box_keeps_only_the_inside_and_the_terrain(self):
        convert(self.ifc, "--out", self.d, "--box=-2,-2,12,9")
        info = read_json(os.path.join(self.d, "scene.json"))
        self.assertNotIn("Fence", {e["name"] for e in info["elements"].values()})
        self.assertIn("IfcSite", {e["type"] for e in info["elements"].values()})

    @unittest.skipUnless(os.environ.get("BLENDER") and os.environ.get("RENDER_ASSETS"), "BLENDER and RENDER_ASSETS are not set")
    def test_render(self):
        convert(self.ifc, "--out", self.d)
        cfg = os.path.join(self.d, "settings.json")
        shutil.copy(os.path.join(HERE, "scene.example.json"), cfg)
        run = lambda *a: subprocess.run([os.environ["BLENDER"], "-b", "--factory-startup", "--disable-autoexec", "-P", os.path.join(HERE, "render.py"), "--",
                                         cfg, "--assets", os.environ["RENDER_ASSETS"], "--width", "320", "--samples", "2", *a], capture_output=True, text=True, encoding="utf-8")
        for view in ("garden", "auto-sw"):
            r = run("--view", view)
            self.assertIn("DONE", r.stdout, r.stdout[-1500:] + r.stderr[-1500:])
            self.assertGreater(os.path.getsize(os.path.join(self.d, view + ".png")), 20000)
        self.assertIn("IfcWindow | Glass - Clear | glass", r.stdout)
        self.assertIn("STOP: no view 'nothing'", run("--view", "nothing").stdout)


if __name__ == "__main__":
    unittest.main()
