"""Mutation tests: a clean synthetic model must stay silent, and each planted defect must be caught by its own rule.

python3 -B test_model_check.py
"""
import copy, json, os, unittest
import model_check as c

LIMITS = json.load(open(os.path.join(c.HERE, "limits.json"), encoding="utf8"))
WPROPS = {"position": "Exterior", "structural": "Load-Bearing Element", "fire": "REI 60", "control": "New"}


def rect(x0, y0, x1, y1):
    return [{"x": x, "y": y} for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]


def el(t, guid, cls, **d):
    return {"type": t, "guid": guid, "class": cls, "id": guid[:6], "floor": 0, "details": d}


def wall(g, a, b):
    return {**el("Wall", g, "Wall", begCoordinate={"x": a[0], "y": a[1]}, endCoordinate={"x": b[0], "y": b[1]}, arcAngle=0, height=2.8, zCoordinate=0,
                 begThickness=.3, buildingMaterialId={"guid": "BM1"}), "props": dict(WPROPS)}


def zone(g, no, name, poly, area):
    return {**el("Zone", g, "Zone", name=name, numberStr=no, isManual=False, height=2.8, stampPosition={"x": 1, "y": 1}, polygonOutline=poly, holes=[]),
            "props": {"calculated": f"{area:.2f}".replace(".", ","), "measured": f"{area:.2f}".replace(".", ",")}}


def slab(g, z, t=.2):
    return el("Slab", g, "Slab", polygonOutline=rect(0, 0, 8, 5), holes=[], zCoordinate=z, thickness=t, offsetFromTop=0, level=z)


def opening(t, g, cls, off, w):
    return el(t, g, cls, ownerElementId={"guid": "W1"}, centerOffset=off, width=w, height=1.2, sillHeight=.9)


def clean():
    sheets = [("A-01", "PLAN PARTER", "Parter (1)")] + [(f"A-0{i}", f"FAȚADA {d}", f"Fațada {d.title()} (1)") for i, d in enumerate(("NORD", "SUD", "EST", "VEST"), 2)]
    survey = [("A-06", "PLAN PARTER", "Parter (2)")] + [(f"A-{i:02}", f"FAȚADA {d}", f"Fațada {d.title()} (2)") for i, d in enumerate(("NORD", "SUD", "EST", "VEST"), 7)]
    layouts = [{"subset": s, "number": n, "name": t, "drawings": [d]} for s, part in (("PROPUNERE", sheets), ("RELEVEU", survey)) for n, t, d in part]
    more = [("General", "PLAN DE ÎNCADRARE"), ("General", "PLAN DE SITUAȚIE"), ("RELEVEU", "POZE RELEVANTE EXTERIOARE"), ("RELEVEU", "SECȚIUNE AA"),
            ("PROPUNERE", "PLAN DE SITUAȚIE"), ("PROPUNERE", "PLAN ÎNVELITOR"), ("PROPUNERE", "SECȚIUNE AA")]
    layouts += [{"subset": s, "number": f"A-{i}", "name": t, "drawings": [f"{t} (1)"]} for i, (s, t) in enumerate(more, 11)]
    views = [{"guid": "V" + l["number"], "type": "ElevationItem" if "FAȚADA" in l["name"] else "StoryItem", "name": l["drawings"][0],
              "source": l["drawings"][0][:-4], "source_guid": "P" + l["number"], "part": l["subset"] if "FAȚADA" in l["name"] else ""} for l in layouts]
    return {"schema": 1, "taken": "2026-01-01T00:00:00", "project": "synthetic", "stories": [{"index": 0, "name": "Parter", "level": 0}],
            "classification": {"used": "Test", "tried": []}, "read_errors": [],
            "elements": [wall("W1", (0, 0), (8, 0)), wall("W2", (8, 0), (8, 5)), wall("W3", (8, 5), (0, 5)), wall("W4", (0, 5), (0, 0)),
                         opening("Window", "WIN1", "Window", 2, 1.2), opening("Door", "DOOR1", "Door", 6, .9), slab("S1", 0), slab("S2", 2.85),
                         zone("Z1", "01", "Cameră", rect(0, 0, 4, 5), 20), zone("Z2", "02", "Bucătărie", rect(4, 0, 8, 5), 20),
                         el("Stair", "ST1", "Stair", stepNum=16, riserHeight=.175, treadDepth=.28, flightWidth=1.0, totalHeight=2.8, zCoordinate=0)],
            "materials": {"BM1": "Brick - Structural", "BM2": "Air Space"}, "layouts": layouts, "views": views, "project_info": {k: True for k in c.INFO_FIELDS},
            "geo": {"latitude": 45.0, "longitude": 25.0, "altitude": 500, "elevation": 500, "crs": "Stereo 70"},
            "drawings": [{"layout": l["number"], "manual": False, "link": "InternalView", "view": "V" + l["number"]} for l in layouts]}


def get(s, g):
    return next(x for x in s["elements"] if x["guid"] == g)


def run(s, **k):
    return {r["rule"]: r for r in c.check(s, LIMITS, **k)}


# rule -> function that plants exactly that defect
def d(guid, **kw):
    return lambda s: get(s, guid)["details"].update(kw)


def p(guid, **kw):
    return lambda s: get(s, guid)["props"].update(kw)


def f(guid, **kw):
    return lambda s: get(s, guid).update(kw)


def add(x):
    return lambda s: s["elements"].append(x)


def house(tag, dx, dy, n=12, step=2.0):
    """A row of n rooms' cross walls, all of different length, so that a moved copy can be recognised."""
    return [wall(f"{tag}{i}", (dx + i * step, dy), (dx + i * step, dy + 3 + i * .1)) for i in range(n)]


def three_buildings(s):
    s["elements"] += house("SV", 100, 0) + house("PR", 100, 40) + house("OLD", 200, 0, step=1.7)


MUTANTS = {
    "M01": f("S1", id=" "), "M02": f("WIN1", **{"class": ""}), "M03": f("DOOR1", **{"class": "Gate"}),
    "M04": p("W1", position="Undefined"), "M05": p("W1", structural="Undefined"), "M06": p("W1", fire="<Undefined>"),
    "M07": d("Z1", isManual=True), "M08": p("Z1", calculated="0,00"), "M09": p("Z1", calculated="0,00", measured="0,00"),
    "M10": d("Z1", height=.39), "M11": d("Z2", numberStr="01"), "M12": d("Z2", polygonOutline=rect(3.5, 0, 8, 5)),
    "M13": lambda s: (get(s, "Z2")["details"].update(name="Camera")), "M14": add(wall("W5", (4, 5), (4, 4.97))),
    "M15": d("WIN1", centerOffset=.58), "M16": d("DOOR1", centerOffset=2.5), "M17": d("W2", begCoordinate={"x": 8.02, "y": 0.0}),
    "M18": lambda s: s["elements"].append({**slab("S3", 2.85), "details": {**slab("S3", 2.85)["details"], "polygonOutline": rect(0, 0, 8.002, 5)}}),
    "S01": lambda s: s["layouts"][0].update(drawings=[]), "S02": lambda s: s["views"][0].update(source="Mansardă"),
    "S03": lambda s: s["layouts"].pop(3), "S04": lambda s: s["layouts"][0].update(number="A-02"), "S05": lambda s: s["drawings"][0].update(manual=True),
    "S06": lambda s: s["views"].append({"guid": "VX", "type": "WorksheetItem", "name": "Detaliu", "source": "Detaliu", "source_guid": "PX", "part": ""}),
    "S07": lambda s: s["layouts"].pop(0), "S08": lambda s: s["views"][2].update(name="Fațada Nord Vest (1)"),
    "S09": lambda s: s["views"].append({"guid": "VS", "type": "SectionItem", "name": "SECȚIUNE CC", "source": "SECȚIUNE CC", "source_guid": "PS", "part": "PROPUNERE"}),
    "S10": lambda s: s["layouts"].pop(10), "S11": lambda s: s["layouts"][11].update(name="PLAN SE SITUAȚIE"),
    "S12": lambda s: s["project_info"].update(PROJECTNUMBER=False), "S13": lambda s: s["geo"].update(altitude=0, elevation=0),
    "M19": three_buildings, "M20": d("W1", buildingMaterialId={"guid": "BM2"}),
    "N01": d("ST1", flightWidth=.8), "N02": d("ST1", riserHeight=.207, treadDepth=.22), "N03": d("ST1", treadDepth=.33),
    "N04": p("Z1", calculated="3,90", measured="3,90"), "N05": d("S2", zCoordinate=2.5),
}


class Tests(unittest.TestCase):
    def test_clean_model_is_silent(self):
        r = run(clean())
        self.assertEqual(r.pop("M19")["status"], "nothing_to_check")  # one small house: no second building to compare
        self.assertEqual({k: (v["status"], v["hits"], v["why"]) for k, v in r.items() if v["status"] != "clear"}, {})

    def test_every_rule_has_a_mutant(self):
        self.assertEqual({r[0] for r in c.RULES}, set(MUTANTS))

    def test_mutants_are_caught(self):
        for rid, plant in MUTANTS.items():
            with self.subTest(rid):
                s = copy.deepcopy(clean())
                plant(s)
                r = run(s)
                self.assertEqual(r[rid]["status"], "finding", r[rid])
                self.assertFalse([k for k, v in r.items() if v["status"] == "error"])

    def test_unreadable_is_not_a_defect_and_not_clear(self):
        s = clean()
        for x in s["elements"]:
            x["class"] = ""
            if x["type"] == "Wall":
                x["props"] = {k: None for k in WPROPS}
            if x["type"] == "Zone":
                x["props"] = {"calculated": None, "measured": None}
        r = run(s)
        for k in ("M02", "M04", "M05", "M06", "M08"):
            self.assertEqual(r[k]["status"], "unverified", k)
        self.assertNotEqual(r["M09"]["status"], "clear")

    def test_wrong_part_and_stale_view_name(self):
        s = clean()
        s["drawings"][1]["view"] = "VA-07"  # survey facade on a proposal sheet
        self.assertIn("RELEVEU", r := " ".join(run(s)["S02"]["hits"]), r)
        s = clean()
        s["views"][2]["name"] = "Fațada Nord Vest (1)"  # right drawing, old name: S08 only
        r = run(s)
        self.assertEqual((r["S02"]["status"], r["S08"]["status"]), ("clear", "finding"))

    def test_bare_opening_is_not_a_wrong_class(self):
        s = clean()
        get(s, "DOOR1")["class"] = "Empty Opening"
        self.assertEqual(run(s)["M03"]["status"], "clear")

    def test_broken_rule_is_reported(self):
        s = clean()
        get(s, "ST1")["details"].pop("flightWidth")
        r = c.check(s, LIMITS)
        self.assertEqual(next(x for x in r if x["rule"] == "N01")["status"], "error")
        text = c.report(s, r, LIMITS)
        self.assertIn("N01", text.split("## Nem tudtam eldönteni")[1])

    def test_only_allowlisted_reads(self):
        ac = c.Archicad(1)
        for n in ("SetDetailsOfElements", "SaveProject", "GetPropertyValuesOfElementsX", "ExecuteCommands"):
            self.assertRaises(PermissionError, ac.tapir, n)
        self.assertRaises(PermissionError, ac.api, "GetPropertyValuesOfElements", {})
        self.assertTrue(all(n.startswith("Get") for n in c.TAPIR_READ | c.API_READ))

    def test_survey_and_proposal_pair(self):
        s = clean()
        s["elements"] += house("SV", 100, 0) + house("PR", 100, 40)
        self.assertEqual(run(s)["M19"]["hits"], [])
        self.assertTrue(c.split_hint(c.Model(s, LIMITS)).startswith("--split-y=22 (the texts"))
        s["part_marks"] = [{"part": "RELEVEU", "x": 100, "y": -5}, {"part": "PROPUNERE", "x": 100, "y": 50}, {"part": "PROPUNERE", "x": 210, "y": 9}]
        self.assertEqual(c.split_hint(c.Model(s, LIMITS)), "--split-y=22")
        for q in s["part_marks"]:
            q["part"] = {"RELEVEU": "PROPUNERE", "PROPUNERE": "RELEVEU"}[q["part"]]
        self.assertEqual(c.split_hint(c.Model(s, LIMITS)), "--split-y=22 --swap")
        self.assertIsNone(c.split_hint(c.Model(s, LIMITS, split_y=22)))
        self.assertIsNone(c.split_hint(c.Model(clean(), LIMITS)))

    def test_leftover_building_is_left_out(self):
        s = clean()
        three_buildings(s)
        s["elements"].append({**opening("Window", "OLDWIN", "Window", 1, .5), "details": {"ownerElementId": {"guid": "OLD3"}}})
        t = c.without(s, [190, -5, 260, 20])
        self.assertEqual(len(s["elements"]) - len(t["elements"]), 13)
        self.assertEqual(run(t)["M19"]["hits"], [])

    def test_material_names_missing_is_unverified(self):
        s = clean()
        get(s, "W1")["details"]["buildingMaterialId"] = {"guid": "BM1"}
        self.assertEqual(run(s)["M20"]["status"], "clear")
        del s["materials"]
        self.assertEqual(run(s)["M20"]["status"], "unverified")

    def test_original_project_is_refused(self):
        class Fake:
            def tapir(self, name, params=None):
                return {"projectLocation": "/x/project/original/a.pln"}
        self.assertRaises(SystemExit, c.collect, Fake())

    def test_other_window_in_front_is_refused(self):
        class Fake:
            def tapir(self, name, params=None):
                return {"GetProjectInfo": {"projectLocation": "/x/work.pln"}, "GetCurrentWindowType": {"currentWindowType": "Layout"}}[name]
        self.assertRaises(SystemExit, c.collect, Fake())

    def test_old_snapshot_is_unverified(self):
        s = clean()
        del s["project_info"], s["geo"]
        r = run(s)
        self.assertEqual((r["S12"]["status"], r["S13"]["status"]), ("unverified", "unverified"))

    def test_each_required_sheet_is_missed(self):
        for i in (10, 11, 12, 13, 14, 15, 16):
            s = clean()
            name = s["layouts"].pop(i)["name"]
            self.assertEqual(run(s)["S10"]["status"], "finding", name)

    def test_misspelled_words_and_normal_titles(self):
        s = clean()
        s["layouts"][13]["name"] = "SECȚUNE AA"
        self.assertIn("sectiune", " ".join(run(s)["S11"]["hits"]))
        for ok in ("TABLOU DE TÂMPLĂRIE FEREASTRĂ", "DETALIU SCARĂ INTERIOARĂ", "ORGANIZARE DE ȘANTIER ETAPA II", "PLAN DEMOLARE", "FAȚADA EST, VEST", "PLAN PIVNIȚĂ"):
            s["layouts"][13]["name"] = ok
            self.assertEqual(run(s)["S11"]["hits"], [], ok)

    def test_split_along_x(self):
        s = clean()
        get(s, "Z1")["details"]["stampPosition"] = {"x": -9, "y": 1}
        MUTANTS["N04"](s)  # small room, but it is in the survey
        self.assertEqual(run(s, split_x=0)["N04"]["hits"], [])
        self.assertEqual(len(run(s)["N04"]["hits"]), 1)

    def test_swapped_sides(self):
        s = clean()
        get(s, "Z1")["details"]["stampPosition"] = {"x": 9, "y": 1}
        MUTANTS["N04"](s)  # small room in the survey, which is on the right here
        self.assertEqual(len(run(s, split_x=8)["N04"]["hits"]), 1)
        self.assertEqual(run(s, split_x=8, parts=("javaslat", "felmérés"))["N04"]["hits"], [])

    def test_only_part_marks_are_stored(self):
        class Fake:
            def tapir(self, name, params=None):
                if name == "GetElementsByType":
                    return {"elements": [1, 2]}
                return {"detailsOfElements": [{"details": {"text": t, "position": {"x": 1, "y": 2}}} for t in ("private note", " Releveu ")]}
        self.assertEqual(c.read_part_marks(Fake()), [{"part": "RELEVEU", "x": 1, "y": 2}])

    def test_project_info_text_is_not_stored(self):
        class Fake:
            def tapir(self, name, params=None):
                if name == "GetGeoLocation":
                    raise c.ReadError("old Tapir")
                return {"fields": [{"projectInfoId": "PROJECTNAME", "projectInfoValue": "secret"}]}
        r = c.read_site(Fake())
        self.assertNotIn("secret", json.dumps(r))
        self.assertEqual((r["project_info"]["PROJECTNAME"], r["project_info"]["PROJECTNUMBER"], r["geo"]), (True, False, None))

    def test_section_with_its_sheet_is_silent(self):
        s = clean()
        MUTANTS["S09"](s)
        s["layouts"].append({"subset": "PROPUNERE", "number": "A-30", "name": "SECȚIUNE CC", "drawings": ["SECȚIUNE CC"]})
        self.assertEqual(run(s)["S09"]["status"], "clear")


if __name__ == "__main__":
    unittest.main()
