#!/usr/bin/env python3
"""Read-only Archicad model and drawing-set checker for Mikado.

collect  reads the open project through Tapir and writes a snapshot (JSON)
check    runs the rules on a snapshot and writes a Hungarian report
run      both

Nothing in this file can change the model: every command name must be on the
exact allowlist below, and all rules work on the snapshot only.
"""
import argparse, collections, datetime, difflib, json, math, os, re, sys, unicodedata, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TAPIR_READ = {"GetProjectInfo", "GetAddOnVersion", "GetStories", "GetElementsByType", "GetDetailsOfElements",
              "GetClassificationsOfElements", "GetAllProperties", "GetPropertyValuesOfElements", "GetDatabases", "GetCurrentWindowType",
              "GetProjectInfoFields", "GetGeoLocation", "GetAttributesByType"}
# API.GetPropertyValuesOfElements is left out on purpose: an empty list crashed Archicad 30.0.0.
API_READ = {"GetAllClassificationSystems", "GetAllClassificationsInSystem", "GetNavigatorItemTree"}
TYPES = ["Wall", "Column", "Beam", "Window", "Door", "Object", "Lamp", "Slab", "Roof", "Mesh", "Zone", "Shell",
         "Skylight", "Morph", "Stair", "Railing"]
WALL_PROPS = {"position": "Position", "structural": "Structural Function", "fire": "Fire Resistance Rating",
              "control": "Renovation Status"}
ZONE_PROPS = {"calculated": "Calculated Area", "measured": "Measured Area"}
EMPTY = {"", "undefined", "<undefined>", "-"}
INFO_FIELDS = {"PROJECTNAME": "projekt neve", "PROJECTNUMBER": "projektszám", "SITEFULLADDRESS": "a telek címe", "CLIENT_FULLNAME": "megrendelő"}
DEFAULT_PLACE = (47.559708, 19.054779)  # Archicad's own start value (Budapest)


# ---------------------------------------------------------------- reading
class ReadError(RuntimeError):
    pass


class Archicad:
    def __init__(self, port=19723):
        self.url = f"http://127.0.0.1:{port}"

    def _post(self, body):
        req = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120))
        except OSError as e:
            raise ReadError(f"Archicad is not reachable: {e}")
        if not r.get("succeeded"):
            raise ReadError(str(r.get("error")))
        return r.get("result") or {}

    def api(self, name, params=None):
        if name not in API_READ:
            raise PermissionError(f"not a permitted read command: {name}")
        body = {"command": "API." + name}
        if params is not None:
            body["parameters"] = params
        return self._post(body)

    def tapir(self, name, params=None):
        if name not in TAPIR_READ:
            raise PermissionError(f"not a permitted read command: {name}")
        r = self._post({"command": "API.ExecuteAddOnCommand", "parameters": {
            "addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": name},
            "addOnCommandParameters": params or {}}})["addOnCommandResponse"]
        if set(r) == {"error"}:
            raise ReadError(f"{name}: {r['error']}")
        return r


def batches(items, n=200):
    for i in range(0, len(items), n):
        yield items[i:i + n]


def property_ids(all_props, wanted, groups):
    out = {}
    for key, name in wanted.items():
        hits = [p for p in all_props if p.get("propertyName") == name]
        hits = [p for g in groups for p in hits if p.get("propertyGroupName") == g] or hits
        if hits:
            out[key] = hits[0]["propertyId"]
    return out


def read_values(ac, elements, ids):
    keys, rows = list(ids), []
    if not keys:
        return [{} for _ in elements]
    for part in batches(elements, 100):
        r = ac.tapir("GetPropertyValuesOfElements", {"elements": part, "properties": [{"propertyId": ids[k]} for k in keys]})
        for row in r["propertyValuesForElements"]:
            vals = row.get("propertyValues", [])
            rows.append({k: (v["propertyValue"].get("value") if "propertyValue" in v else None) for k, v in zip(keys, vals)})
    return rows


def read_classes(ac, elements):
    """Use the system that classifies the most elements; never assume its name."""
    best = None
    tried = []
    for s in ac.api("GetAllClassificationSystems")["classificationSystems"]:
        sid, names = s["classificationSystemId"], {}

        def walk(n):
            if isinstance(n, list):
                for x in n:
                    walk(x)
            elif isinstance(n, dict):
                c = n.get("classificationItem", n)
                if "classificationItemId" in c:
                    names[c["classificationItemId"]["guid"].upper()] = c["id"]
                for v in c.values():
                    walk(v)
        walk(ac.api("GetAllClassificationsInSystem", {"classificationSystemId": sid}))
        got = []
        for part in batches(elements):
            r = ac.tapir("GetClassificationsOfElements", {"elements": part, "classificationSystemIds": [{"classificationSystemId": sid}]})
            for x in r["elementClassifications"]:
                k = (x.get("classificationIds") or [{"error": 1}])[0]
                k = k.get("classificationId", k)
                g = ((k.get("classificationItemId") or {}).get("guid") or "").upper()
                got.append("?" if "error" in k else names.get(g, ""))
        n = sum(1 for x in got if x not in ("", "?"))
        tried.append({"name": s["name"], "version": s.get("version"), "classified": n})
        if best is None or n > best[0]:
            best = (n, f"{s['name']} {s.get('version', '')}".strip(), got)
    return (best[1], best[2], tried) if best else (None, ["?"] * len(elements), tried)


def read_views(ac):
    """Views the user saved, each with the name of its real source; views in the automatic clone folders are left out."""
    def flat(tree):
        out = []

        def walk(n, clone=False):
            i = n.get("navigatorItem", n)
            out.append((i, clone))
            for c in i.get("children", []) or []:
                walk(c, clone or i.get("type") == "UndefinedItem")
        walk(ac.api("GetNavigatorItemTree", {"navigatorTreeId": {"type": tree}})["navigatorTree"]["rootItem"])
        return out
    guid = lambda x: (x or {}).get("guid")
    source = {guid(i.get("navigatorItemId")): i for i, _ in flat("ProjectMap")}
    views = []
    for i, clone in flat("ViewMap"):
        src = source.get(guid(i.get("sourceNavigatorItemId")))
        if src and not clone and i["type"] in ("StoryItem", "SectionItem", "ElevationItem", "InteriorElevationItem", "WorksheetItem", "DetailItem"):
            views.append({"guid": guid(i["navigatorItemId"]), "type": i["type"], "name": i["name"].strip(), "source": src["name"].strip(),
                          "source_guid": guid(src["navigatorItemId"]), "part": (src.get("prefix") or "").strip()})
    return views


def read_layouts(ac):
    out = []

    def walk(n, subset=""):
        i = n.get("navigatorItem", n)
        if i.get("type") == "SubsetItem":
            subset = i["name"]
        if i.get("type") == "LayoutItem":
            out.append({"subset": subset, "number": i.get("prefix", ""), "name": i["name"],
                        "drawings": [c["navigatorItem"]["name"] for c in i.get("children", [])]})
        for c in i.get("children", []):
            walk(c, subset)
    walk(ac.api("GetNavigatorItemTree", {"navigatorTreeId": {"type": "LayoutBook"}})["navigatorTree"]["rootItem"])
    views = read_views(ac)
    drawings = []
    for db in ac.tapir("GetDatabases")["databases"]:
        if db["type"] != "Layout":
            continue
        e = ac.tapir("GetElementsByType", {"elementType": "Drawing", "databases": [{"databaseId": db["databaseId"]}]}).get("elements", [])
        for d in (ac.tapir("GetDetailsOfElements", {"elements": e})["detailsOfElements"] if e else []):
            x = d.get("details", {})
            drawings.append({"layout": db.get("referenceId"), "manual": x.get("manualUpdate"), "link": x.get("linkType"),
                             "view": (x.get("sourceNavigatorItemId") or {}).get("guid")})
    return out, drawings, views


def read_site(ac):
    """Which project info fields are filled (never their text), and the geographic setting. Missing commands leave None."""
    out = {"project_info": None, "geo": None}
    try:
        rows = ac.tapir("GetProjectInfoFields").get("fields", [])
        have = {x.get("projectInfoId"): bool((x.get("projectInfoValue") or "").strip()) for x in rows}
        out["project_info"] = {k: have.get(k, False) for k in INFO_FIELDS} if have else None
    except ReadError:
        pass
    try:
        g = ac.tapir("GetGeoLocation")
        place, survey = g["projectLocation"], g.get("surveyPoint") or {}
        out["geo"] = {"latitude": place["latitude"], "longitude": place["longitude"], "altitude": place["altitude"],
                      "elevation": ((survey.get("position") or {}).get("elevation") or 0),
                      "crs": (survey.get("geoReferencingParameters") or {}).get("crsName") or ""}
    except (ReadError, KeyError):
        pass
    return out


def read_part_marks(ac):
    """Where the plain texts RELEVEU and PROPUNERE stand on the plan. No other text is stored."""
    out = []
    try:
        for part in batches(ac.tapir("GetElementsByType", {"elementType": "Text"}).get("elements", [])):
            for x in ac.tapir("GetDetailsOfElements", {"elements": part})["detailsOfElements"]:
                d = x.get("details") or {}
                word = (d.get("text") or "").strip().upper()
                if word in ("RELEVEU", "PROPUNERE"):
                    out.append({"part": word, "x": d["position"]["x"], "y": d["position"]["y"]})
    except (ReadError, KeyError):
        pass
    return out


def collect(ac):
    info = ac.tapir("GetProjectInfo")
    path = info.get("projectLocation") or ""
    if "/original/" in path.replace("\\", "/").lower():  # keep the untouched project in a folder named "original"
        raise SystemExit("Az eredeti, írásvédett projekt van nyitva. Nyisd meg a munkamásolatot.")
    window = ac.tapir("GetCurrentWindowType").get("currentWindowType")
    if window != "FloorPlan":  # with a sheet or section in front Archicad returns no model elements, which would look like a clean model
        raise SystemExit(f"Most nem az alaprajz ablaka van elöl ({window}), ezért a modell elemei nem olvashatók. Válts alaprajzra, és indítsd újra.")
    snap = {"schema": 1, "taken": datetime.datetime.now().isoformat(timespec="seconds"), "project": info.get("projectName"),
            "path": path, "tapir": ac.tapir("GetAddOnVersion").get("version"), "stories": ac.tapir("GetStories")["stories"],
            "elements": [], "read_errors": []}
    refs = []
    for t in TYPES:
        try:
            refs += [(t, e) for e in ac.tapir("GetElementsByType", {"elementType": t}).get("elements", [])]
        except ReadError as e:
            snap["read_errors"].append(f"{t}: {e}")
    elements = [e for _, e in refs]
    details = []
    for part in batches(elements):
        details += ac.tapir("GetDetailsOfElements", {"elements": part})["detailsOfElements"]
    system, classes, tried = read_classes(ac, elements)
    snap["classification"] = {"used": system, "tried": tried}
    for (t, e), d, c in zip(refs, details, classes):
        row = {"type": t, "guid": e["elementId"]["guid"], "class": c}
        if "error" in d:
            row["error"] = str(d["error"])
        else:
            row.update(id=d.get("id"), floor=d.get("floorIndex"), details=d.get("details", {}))
        snap["elements"].append(row)
    props = ac.tapir("GetAllProperties")["properties"]
    for t, wanted, groups in (("Wall", WALL_PROPS, ["CategoryPropertyDefinitionGroup", "GENERAL RATINGS"]), ("Zone", ZONE_PROPS, ["Zone"])):
        ids = property_ids(props, wanted, groups)
        rows = [x for x in snap["elements"] if x["type"] == t]
        for x, v in zip(rows, read_values(ac, [{"elementId": {"guid": x["guid"]}} for x in rows], ids)):
            x["props"] = v
    try:
        snap["materials"] = {a["attributeId"]["guid"]: a["name"] for a in ac.tapir("GetAttributesByType", {"attributeType": "BuildingMaterial"})["attributes"]}
    except (ReadError, KeyError):
        snap["materials"] = None
    snap["part_marks"] = read_part_marks(ac)
    snap["layouts"], snap["drawings"], snap["views"] = read_layouts(ac)
    snap.update(read_site(ac))
    return snap


# ---------------------------------------------------------------- helpers
def plain(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()


def number(v):
    try:
        return float(str(v).replace("\u00a0", "").replace(" ", "").replace(",", "."))
    except (TypeError, ValueError):
        return None


def inside(p, poly):
    r = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a["y"] > p[1]) != (b["y"] > p[1]) and p[0] < (b["x"] - a["x"]) * (p[1] - a["y"]) / (b["y"] - a["y"]) + a["x"]:
            r = not r
    return r


def covers(p, d):
    return inside(p, d["polygonOutline"]) and not any(inside(p, h.get("polygonOutline", h) if isinstance(h, dict) else h) for h in d.get("holes", []))


def box(poly):
    xs, ys = [q["x"] for q in poly], [q["y"] for q in poly]
    return min(xs), min(ys), max(xs), max(ys)


def grid(b, n=40):
    dx, dy = (b[2] - b[0]) / n, (b[3] - b[1]) / n
    return [(b[0] + (i + .5) * dx, b[1] + (j + .5) * dy) for i in range(n) for j in range(n)], dx * dy


def wall_length(d):
    a, b = d["begCoordinate"], d["endCoordinate"]
    straight = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
    arc = abs(d.get("arcAngle") or 0)
    return straight * arc / (2 * math.sin(arc / 2)) if 1e-6 < arc < 2 * math.pi - 1e-6 else straight


class Model:
    def __init__(self, snap, limits, split_y=None, parts=("felmérés", "javaslat"), split_x=None):
        # parts[0] is the lower or left side
        self.s, self.limits, self.parts = snap, limits, parts
        self.axis, self.split = ("x", split_x) if split_x is not None else ("y", split_y)
        self.ok = [x for x in snap["elements"] if "error" not in x]
        self.floor_names = {s["index"]: s["name"] or str(s["index"]) for s in snap["stories"]}
        self.levels = {s["index"]: s["level"] for s in snap["stories"]}

    def of(self, *t):
        return [x for x in self.ok if x["type"] in t]

    def zone_part(self, z):
        if self.split is None:
            return ""
        return self.parts[0] if z["details"]["stampPosition"][self.axis] < self.split else self.parts[1]

    def zone_name(self, z):
        d = z["details"]
        where = ", ".join(filter(None, [self.zone_part(z), self.floor_names.get(z["floor"], "?")]))
        return f"{d.get('numberStr', '')} {d.get('name', '')} ({where})".strip()

    def tag(self, x):
        return f"{x.get('id') or x['type']} [{x['guid'][:8]}]"


RULES = []


def rule(rid, group, title):
    def deco(f):
        RULES.append((rid, group, title, f))
        return f
    return deco


def res(checked, hits, method, why="", norm=None, status=None, severity="fix"):
    return {"checked": checked, "hits": hits, "method": method, "why": why, "norm": norm, "severity": severity,
            "status": status or ("finding" if hits else "clear" if checked else "nothing_to_check")}


# ---------------------------------------------------------------- model rules
@rule("M01", "model", "Elem azonosító nélkül")
def r_id(m):
    return res(len(m.ok), [m.tag(x) for x in m.ok if not (x.get("id") or "").strip()], "elemazonosító mező", "Nem köthető mennyiséghez.")


@rule("M02", "model", "Elem besorolás nélkül")
def r_unclassified(m):
    pool = [x for x in m.ok if x["class"] != "?"]
    if not any(x["class"] for x in pool):
        return res(len(pool), [], "osztályozás", status="unverified", why="Egyetlen elem sem olvasható be osztállyal. Ez lehet olvasási hiba is, ezért nem mondom hibának.")
    n = collections.Counter(x["type"] for x in pool)
    miss = collections.Counter(x["type"] for x in pool if not x["class"])
    names = {"Window": "ablak", "Door": "ajtó", "Slab": "födém", "Object": "tárgy", "Wall": "fal", "Zone": "zóna", "Roof": "tető", "Beam": "gerenda", "Column": "oszlop"}
    return res(len(pool), [f"{names.get(t, t)}: {c} / {n[t]}" for t, c in miss.most_common()],
               f"rendszer: {m.s['classification']['used']}", "Az IFC-ben általános elem lehet belőle, a kimutatásból kimaradhat."
               + (" Meglévő vagy átalakított nyílásnál ez szándékos lehet: az ajtó- és ablaklista az osztályra szűr." if miss["Window"] + miss["Door"] else ""),
               severity="ask")


@rule("M03", "model", "Ajtó vagy ablak rossz osztályban")
def r_wrong_class(m):
    good = {"Door": ("door", "empty opening"), "Window": ("window", "empty opening")}  # a bare opening stays out of the schedules
    pool = [x for x in m.of("Door", "Window") if x["class"] not in ("", "?")]
    c = collections.Counter((x["type"], x["class"]) for x in pool if not any(g in plain(x["class"]) for g in good[x["type"]]))
    return res(len(pool), [f"{n} {'ajtó' if t == 'Door' else 'ablak'} „{k}” osztályban" for (t, k), n in c.most_common()],
               "osztály neve", "Az ajtó- és ablaklista téves lehet. Valódi kapunál a „Gate” helyes lehet.", severity="ask")


def wall_prop(m, key, title, why):
    pool = m.of("Wall")
    control = [x for x in pool if (x.get("props") or {}).get("control") not in (None, "")]
    read = [x for x in pool if (x.get("props") or {}).get(key) is not None]
    if pool and (not control or not read):
        return res(len(pool), [], title, status="unverified", why="A tulajdonság nem olvasható ki, ezért nem mondom hibának.")
    miss = [x for x in read if plain(str(x["props"][key])) in EMPTY]
    hits = [f"mind a {len(read)} fal"] if miss and len(miss) == len(read) else [m.tag(x) for x in miss]
    return res(len(read), hits, f"„{title}” tulajdonság; kontroll: ugyanott a Renovation Status {len(control)} falon olvasható", why)


@rule("M04", "model", "Fal külső/belső adat nélkül")
def r_position(m):
    return wall_prop(m, "position", "Position", "A homlokzati falat nem lehet kiszűrni.")


@rule("M05", "model", "Fal teherhordó adat nélkül")
def r_structural(m):
    return wall_prop(m, "structural", "Structural Function", "A teherhordó falat nem lehet kiszűrni. A választ az építész vagy a statikus adja.")


@rule("M06", "model", "Fal tűzállósági adat nélkül")
def r_fire(m):
    return wall_prop(m, "fire", "Fire Resistance Rating", "Az IFC-ből hiányzik. Az értéket tűzvédelmi szakember adja.")


@rule("M07", "model", "Kézzel rajzolt helyiség")
def r_manual(m):
    z = m.of("Zone")
    hit = [m.zone_name(x) for x in z if x["details"].get("isManual")]
    return res(len(z), hit if len(hit) < len(z) else ([f"mind a {len(z)} helyiség"] if z else []), "zóna szerkesztési módja", "A terület nem követi a falat.")


@rule("M08", "model", "A helyiség két területadata eltér")
def r_zone_area(m):
    hits, n, bad = [], 0, 0
    for x in m.of("Zone"):
        a, b = (number((x.get("props") or {}).get(k)) for k in ("calculated", "measured"))
        if a is None or b is None:
            bad += 1
            continue
        n += 1
        if abs(a - b) > max(.01 * max(a, b), .02):
            hits.append(f"{m.zone_name(x)}: számított {a:.2f}, mért {b:.2f} m²")
    return res(n, hits, f"Calculated és Measured Area, 1% tűrés; nem olvasható: {bad}", "A lista és a pecsét mást írhat ki.",
               status="unverified" if bad and not n else None)


@rule("M09", "model", "Nulla területű helyiség")
def r_zero(m):
    hits, n = [], 0
    for x in m.of("Zone"):
        b = number((x.get("props") or {}).get("measured"))
        if b is not None:
            n += 1
            if b < .05:
                hits.append(m.zone_name(x))
    return res(n, hits, "Measured Area", "Fölösleges sor a helyiséglistában.")


@rule("M10", "model", "Hibás helyiségmagasság a zónában")
def r_zone_height(m):
    z = m.of("Zone")
    hits = [f"{m.zone_name(x)}: {x['details']['height']:.2f} m" for x in z if x["details"]["height"] < 1.5]
    if z and len(hits) == len(z):
        hits = [f"mind a {len(z)} helyiség, legfeljebb {max(x['details']['height'] for x in z):.2f} m"]
    return res(len(z), hits, "zóna magassága", "A légtér nem számolható.")


@rule("M11", "model", "Ismétlődő helyiségszám")
def r_zone_number(m):
    g = collections.defaultdict(list)
    for x in m.of("Zone"):
        area = number((x.get("props") or {}).get("measured"))
        if area is None or area >= .05:  # zero-area zones are M09
            g[m.zone_part(x), x["floor"], x["details"].get("numberStr")].append(x)
    hits = [f"{k[2] or '(üres)'}, {', '.join(filter(None, [k[0], m.floor_names.get(k[1])]))}: " + " / ".join(x["details"]["name"] for x in v) for k, v in g.items() if len(v) > 1]
    return res(len(m.of("Zone")), hits, "szám szintenként, nulla területű zónák nélkül", "A helyiség nem azonosítható. Külön épületrésznél lehet szándékos.", severity="ask")


@rule("M12", "model", "Egymást fedő helyiségek")
def r_zone_overlap(m):
    z, hits = m.of("Zone"), []
    for i, a in enumerate(z):
        for b in z[i + 1:]:
            if a["floor"] != b["floor"]:
                continue
            p, q = box(a["details"]["polygonOutline"]), box(b["details"]["polygonOutline"])
            c = max(p[0], q[0]), max(p[1], q[1]), min(p[2], q[2]), min(p[3], q[3])
            if c[2] - c[0] < .02 or c[3] - c[1] < .02:
                continue
            pts, cell = grid(c)
            s = cell * sum(covers(t, a["details"]) and covers(t, b["details"]) for t in pts)
            if s > .05:
                hits.append(f"{m.zone_name(a)} és {m.zone_name(b)}: kb. {s:.2f} m²")
    return res(len(z), hits, "a két sokszög közös része, rácsos becslés", "A terület kétszer számít.")


@rule("M13", "model", "Ugyanaz a helyiségnév több írásmóddal")
def r_names(m):
    g = collections.defaultdict(collections.Counter)
    for x in m.of("Zone"):
        n = x["details"].get("name", "").strip()
        g[plain(n)][n] += 1
    return res(len(m.of("Zone")), [" / ".join(f"{k} ({c})" for k, c in v.items()) for v in g.values() if len(v) > 1], "ékezet nélküli összevetés", "Egyenetlen felirat.")


@rule("M14", "model", "Nagyon rövid fal (20 cm alatt)")
def r_short(m):
    w = m.of("Wall")
    return res(len(w), [f"{m.tag(x)}, {m.floor_names.get(x['floor'])}: {wall_length(x['details']) * 100:.0f} cm" for x in w if wall_length(x["details"]) < .2],
               "referenciavonal hossza", "Gyakran véletlen maradék.", severity="ask")


@rule("M15", "model", "Nyílás kilóg a falból")
def r_opening(m):
    w = {x["guid"]: x["details"] for x in m.of("Wall")}
    hits, n = [], 0
    for x in m.of("Window", "Door"):
        d = x["details"]
        h = w.get((d.get("ownerElementId") or {}).get("guid"))
        if not h:
            continue
        n += 1
        length, c, half = wall_length(h), d["centerOffset"], d["width"] / 2
        over = max(half - c, c + half - length)
        if over > .005:
            hits.append(f"{m.tag(x)}: {over * 100:.0f} cm oldalra")
        top = d["sillHeight"] + d["height"] - h["height"]
        if top > .005:
            hits.append(f"{m.tag(x)}: {top * 100:.0f} cm felfelé")
    return res(n, hits, "nyílás helye és mérete a fal hosszához és magasságához mérve", "Hibás metszet és mennyiség.")


@rule("M16", "model", "Átfedő nyílások")
def r_opening_overlap(m):
    g, hits, n = collections.defaultdict(list), [], 0
    for x in m.of("Window", "Door"):
        d = x["details"]
        n += 1
        o = (d.get("ownerElementId") or {}).get("guid")
        for y in g[o]:
            e = y["details"]
            if abs(d["centerOffset"] - e["centerOffset"]) < (d["width"] + e["width"]) / 2 - .005 and \
                    min(d["sillHeight"] + d["height"], e["sillHeight"] + e["height"]) - max(d["sillHeight"], e["sillHeight"]) > .005:
                hits.append(f"{m.tag(x)} és {m.tag(y)}")
        g[o].append(x)
    return res(n, hits, "azonos falban lévő nyílások", "Két elem ugyanazon a helyen.")


@rule("M17", "model", "Falvég kis hézaggal (5 cm alatt)")
def r_gap(m):
    w, hits = m.of("Wall"), []
    for x in w:
        for k in ("begCoordinate", "endCoordinate"):
            p, best = x["details"][k], 9
            for y in w:
                if y is x or y["floor"] != x["floor"]:
                    continue
                a, b = y["details"]["begCoordinate"], y["details"]["endCoordinate"]
                vx, vy = b["x"] - a["x"], b["y"] - a["y"]
                q = vx * vx + vy * vy
                t = 0 if q == 0 else max(0, min(1, ((p["x"] - a["x"]) * vx + (p["y"] - a["y"]) * vy) / q))
                best = min(best, math.hypot(p["x"] - a["x"] - t * vx, p["y"] - a["y"] - t * vy))
            if .001 <= best < .05:
                hits.append(f"{m.tag(x)}, {m.floor_names.get(x['floor'])}: {best * 1000:.0f} mm")
    return res(2 * len(w), hits, "falvég távolsága a legközelebbi referenciavonaltól; íves falnál közelítés", "A sarok nyitva maradhat.")


@rule("M18", "model", "Kettőzött elem ugyanazon a helyen")
def r_duplicate(m):
    g = collections.defaultdict(list)
    for x in m.ok:
        d = x["details"]
        geo = {k: d.get(k) for k in ("polygonOutline", "begCoordinate", "endCoordinate", "origin", "zCoordinate", "thickness", "begThickness", "height",
                                     "ownerElementId", "centerOffset", "sillHeight", "width", "dimensions", "angle", "level") if d.get(k) is not None}
        if any(k in geo for k in ("polygonOutline", "begCoordinate", "origin", "ownerElementId")) and x["type"] != "Zone":
            if x["type"] == "Skylight":
                geo["anchor"] = d.get("anchorPosition")
            lib = (d.get("libPart") or {}).get("name")
            g[x["type"], x["floor"], lib, json.dumps(geo, sort_keys=True)].append(x)
    dup = [v for v in g.values() if len(v) > 1]
    same = {x["guid"] for v in dup for x in v}
    flat = [x for x in m.of("Slab", "Roof", "Mesh") if x["guid"] not in same and x["details"].get("polygonOutline")]
    for i, x in enumerate(flat):  # copies whose outline differs by millimetres
        p = x["details"]
        for y in flat[i + 1:]:
            q = y["details"]
            if x["type"] != y["type"] or any(abs((p.get(k) or 0) - (q.get(k) or 0)) > .01 for k in ("zCoordinate", "thickness")):
                continue
            a, b = box(p["polygonOutline"]), box(q["polygonOutline"])
            if max(abs(u - v) for u, v in zip(a, b)) > .01:
                continue
            pts = [t for t in grid(a, 20)[0] if covers(t, p) or covers(t, q)]
            if pts and sum(covers(t, p) and covers(t, q) for t in pts) > .95 * len(pts):
                dup.append([x, y])
    return res(sum(map(len, g.values())), [" = ".join(m.tag(x) for x in v) for v in dup], "azonos típus, hely és méret, födémnél és tetőnél 1 cm tűréssel", "Dupla mennyiség.")


def wall_box(x):
    return box([x["details"]["begCoordinate"], x["details"]["endCoordinate"]])


def buildings(m, gap=4, least=10):
    """Groups of walls that stand at least `gap` metres apart; small groups (fences, stray walls) are left out."""
    walls = m.of("Wall")
    boxes, group = [wall_box(x) for x in walls], list(range(len(walls)))

    def root(i):
        while group[i] != i:
            i = group[i]
        return i
    for i, a in enumerate(boxes):
        for j, b in enumerate(boxes[:i]):
            if a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]:
                group[root(i)] = root(j)
    out = collections.defaultdict(list)
    for i, x in enumerate(walls):
        out[root(i)].append(x)
    return [g for g in out.values() if len(g) >= least]


def group_box(g):
    b = [wall_box(x) for x in g]
    return min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b)


def copy_pairs(m):
    """Pairs of buildings where one is a moved copy of the other (survey and proposal): [(i, j, dx, dy, same walls)]."""
    g, out = buildings(m), []
    start = lambda x: (x["details"]["begCoordinate"]["x"], x["details"]["begCoordinate"]["y"], round(wall_length(x["details"]), 2), x["floor"])
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            c = collections.Counter((round(b[0] - a[0], 1), round(b[1] - a[1], 1)) for a in map(start, g[i]) for b in map(start, g[j]) if a[2:] == b[2:])
            if c and c.most_common(1)[0][1] >= .3 * min(len(g[i]), len(g[j])):
                (dx, dy), n = c.most_common(1)[0]
                out.append((i, j, dx, dy, n))
    return g, out


def split_hint(m):
    """The --split option that separates the survey from the proposal, or None."""
    g, pairs = copy_pairs(m)
    if not pairs or m.split is not None:
        return None
    i, j, dx, dy, _ = max(pairs, key=lambda q: q[4])
    k = 0 if abs(dx) > abs(dy) else 1
    a, b = sorted((group_box(g[i]), group_box(g[j])), key=lambda q: q[k])
    if a[k + 2] >= b[k]:
        return None
    at = round((a[k + 2] + b[k]) / 2)
    score = {True: 0, False: 0}  # texts that say survey, minus texts that say proposal, on each side
    for q in m.s.get("part_marks") or []:
        score[q["xy"[k]] < at] += 1 if q["part"] == "RELEVEU" else -1
    note = " (the texts on the plan do not say which side is the survey: look)" if score[True] == score[False] else ""
    return f"--split-{'xy'[k]}={at}" + (" --swap" if score[True] < score[False] else "") + note


@rule("M19", "model", "Külön álló épület, amelynek nincs párja a másik modellrészben")
def r_stray_building(m):
    g, pairs = copy_pairs(m)
    if not pairs:  # one model only: nothing to compare with
        return res(len(g), [], "falcsoportok, legalább 4 m távolság és 10 fal", why="" if g else "Nincs elég fal.")
    paired, hits = {i for q in pairs for i in q[:2]}, []
    for i, w in enumerate(g):
        if i in paired:
            continue
        b = group_box(w)
        rooms = [z["details"].get("name", "") for z in m.of("Zone") if b[0] <= z["details"]["stampPosition"]["x"] <= b[2] and b[1] <= z["details"]["stampPosition"]["y"] <= b[3]]
        hits.append(f"{len(w)} fal, {len(rooms)} helyiség ({', '.join(list(dict.fromkeys(rooms))[:4]) or 'név nélkül'}), x {b[0]:.0f}..{b[2]:.0f}, y {b[1]:.0f}..{b[3]:.0f}")
    return res(len(g), hits, "falcsoportok, legalább 4 m távolság és 10 fal; a pár az eltolt másolat",
               "Új melléképületnél rendben van. Ha korábbi projekt maradéka, belekerül a mennyiségbe, az IFC-be és a homlokzatok hátterébe.", severity="ask")


@rule("M20", "model", "Fal vagy födém levegő anyagból")
def r_air(m):
    names = m.s.get("materials")
    pool = [x for x in m.of("Wall", "Slab") if (x["details"].get("buildingMaterialId") or {}).get("guid")]
    if not names:
        return res(len(pool), [], "építőanyag neve", status="unverified" if pool else None, why="Az anyagok neve nem olvasható, vagy régi a pillanatkép.")
    c = collections.Counter((x["type"], names.get(x["details"]["buildingMaterialId"]["guid"], "")) for x in pool)
    return res(len(pool), [f"{n} {'fal' if t == 'Wall' else 'födém'} anyaga „{k}”" for (t, k), n in c.most_common() if plain(k).startswith("air")],
               "egyrétegű falak és födémek építőanyaga; réteges szerkezet nélkül",
               "A rajzon jó lehet a kitöltés, de a mennyiség levegőt mutat, és egyes IFC-fordítók kihagyják a falat.", severity="ask")


# ---------------------------------------------------------------- drawing set rules
GROUPS = [{"nord", "sud", "est", "vest"}, {"demisol", "subsol", "parter", "etaj", "mansarda", "invelitor"},
          {"aa", "bb", "cc", "dd", "ee"}]


def words(s):
    return set(re.findall(r"[a-z]+", plain(s)))


@rule("S01", "sheets", "Üres tervlap")
def r_empty(m):
    ls = m.s["layouts"]
    return res(len(ls), [f"{l['number']} {l['name']}" for l in ls if not l["drawings"]], "elhelyezett rajzok száma", "Hiányos tervcsomag, ha a lap kell.")


def placed(m, number=None):
    """(sheet, view) for the drawings that show a saved view."""
    by = {v["guid"]: v for v in m.s.get("views", [])}
    return [(d["layout"], by[d["view"]]) for d in m.s["drawings"] if d.get("view") in by and number in (None, d["layout"])]


@rule("S02", "sheets", "A lap címe és a rajta lévő rajz nem egyezik")
def r_title(m):
    hits, parts = [], {plain(l["subset"]) for l in m.s["layouts"]}
    for l in m.s["layouts"]:
        real = [v for _, v in placed(m, l["number"])]
        names = [v["source"] for v in real] or l["drawings"]  # the view name can be out of date, its source is not
        have = set().union(*map(words, names)) if names else set()
        for g in GROUPS:
            a, b = words(l["name"]) & g, have & g
            if a and b and not a <= b:
                hits.append(f"{l['number']} {l['name']}: a rajz forrása „{', '.join(names)}”")
        for v in real:
            if v["part"] and plain(v["part"]) in parts and plain(v["part"]) != plain(l["subset"]):
                hits.append(f"{l['number']} {l['name']}: a rajz a(z) {v['part']} részből való")
    return res(len(m.s["layouts"]), hits, "égtáj, szint és metszetjel a lap címében és a nézet forrásában", "Rossz rajz vagy rossz név.", severity="ask")


@rule("S03", "sheets", "Hiányzó homlokzat")
def r_facades(m):
    g = collections.defaultdict(set)
    for l in m.s["layouts"]:
        if "fatada" in plain(l["name"]):
            g[l["subset"]] |= words(l["name"]) & GROUPS[0]
    hits = [f"{k or 'tervkönyv'}: nincs {', '.join(sorted(GROUPS[0] - v))} homlokzati lap" for k, v in g.items() if v and GROUPS[0] - v]
    st = None if g else "unverified"
    return res(len(g), hits, "a „Fațada” lapok égtájai laptípusonként", "Minden homlokzat kell a tervcsomagba." if g else "Nem találtam „Fațada” nevű lapot.", norm="all_facades", status=st)


@rule("S04", "sheets", "Hiányzó vagy ismétlődő lapszám")
def r_numbers(m):
    c = collections.Counter(l["number"] for l in m.s["layouts"])
    return res(len(m.s["layouts"]), [f"{k or '(üres)'}: {n} lap" for k, n in c.items() if n > 1 or not k], "lapszám")


@rule("S05", "sheets", "Kézi frissítésű rajz")
def r_manual_update(m):
    d = [x for x in m.s["drawings"] if x["manual"] is not None and x["link"] != "Image"]
    n = sum(1 for x in d if x["manual"])
    return res(len(d), [f"{n} / {len(d)} rajz"] if n else [], "frissítés módja, képek nélkül", "Kiadás előtt frissíteni kell, különben régi rajz maradhat.")


@rule("S06", "sheets", "Elmentett rajz, amely egyik lapon sincs")
def r_unplaced(m):
    pool = [v for v in m.s.get("views", []) if v["type"] != "StoryItem"]
    if not pool:
        return res(0, [], "", status="unverified", why="A nézetek nem olvashatók ki.")
    used = {v["source_guid"] for _, v in placed(m)}
    names = {v["source_guid"]: " ".join(filter(None, [v["part"], v["source"]])) for v in pool}
    return res(len(names), [n for g, n in names.items() if g not in used], "metszet, homlokzat, munkalap és részlet elmentett nézettel",
               "Lehet kész rajz, amelyről lemaradt a lap, vagy félbehagyott vázlat.", severity="ask")


@rule("S07", "sheets", "A felmérés lapjának nincs párja a javaslatban")
def r_pair(m):
    kinds, have = ("plan", "fatada", "sectiune"), collections.defaultdict(set)
    for l in m.s["layouts"]:
        w = words(l["name"])
        for k in kinds:
            if k in w:
                have[plain(l["subset"])] |= {(k, t) for g in GROUPS for t in w & g}
    a, b = have.get("releveu", set()), have.get("propunere", set())
    if not a or not b:
        return res(0, [], "", status="unverified", why="Nincs RELEVEU és PROPUNERE rész a tervkönyvben.")
    return res(len(a), [f"PROPUNERE: nincs {k.upper()} {t.upper()}" for k, t in sorted(a - b)], "alaprajz, homlokzat és metszet a két részben", "A meglévő és a javasolt állapot nem vethető össze.", severity="ask")


@rule("S08", "sheets", "A lapon lévő nézet neve mást mond, mint a forrása")
def r_view_name(m):
    p = placed(m)
    hits = [f"{n}: a nézet neve „{v['name']}”, a forrása „{v['source']}”" for n, v in p
            if any((words(v["name"]) & g) and (words(v["source"]) & g) and not words(v["name"]) & g <= words(v["source"]) & g for g in GROUPS)]
    return res(len(p), hits, "égtáj, szint és metszetjel a két névben", "A rajz jó lehet, de a név félrevezet.", severity="ask")


@rule("S09", "sheets", "Metszet, amelynek nincs lapja")
def r_section_sheet(m):
    want, have = collections.defaultdict(set), collections.defaultdict(set)
    for v in m.s.get("views", []):
        if v["type"] == "SectionItem":
            want[plain(v["part"])] |= words(v["source"]) & GROUPS[2]
    for l in m.s["layouts"]:
        if "sectiune" in words(l["name"]):
            have[plain(l["subset"])] |= words(l["name"]) & GROUPS[2]
    parts = {plain(l["subset"]) for l in m.s["layouts"]}
    want = {p: w for p, w in want.items() if p in parts and w}
    if not want:
        return res(len(m.s["layouts"]), [], "metszetjel a metszet és a lap nevében")
    return res(sum(map(len, want.values())), [f"{p.upper()}: nincs SECȚIUNE {t.upper()} lap" for p, w in want.items() for t in sorted(w - have[p])],
               "metszetjel (AA, BB, CC) a metszet és a lap nevében", "Csak az alaprajzra rajzolt, metszet nélküli jelet ez nem látja.", severity="ask")


REQUIRED = [  # (part of the book, words of the title, what the report says)
    ("", ("incadrare",), "PLAN DE ÎNCADRARE"), ("existing", ("situatie",), "PLAN DE SITUAȚIE a meglévő állapotról"),
    ("propunere", ("situatie",), "PLAN DE SITUAȚIE a javasolt állapotról"), ("existing", ("poze", "fotografii", "foto"), "fotólap a meglévő állapotról"),
    ("releveu", ("plan",), "felmérési alaprajz"), ("releveu", ("fatada", "fatade"), "felmérési homlokzat"), ("releveu", ("sectiune", "sectiuni"), "felmérési metszet"),
    ("propunere", ("invelitor", "invelitoare", "acoperis", "terasa"), "javasolt tetőfelülnézet"),
    ("propunere", ("sectiune", "sectiuni"), "javasolt metszet")]


@rule("S10", "sheets", "Hiányzó kötelező lap")
def r_required(m):
    ls = m.s["layouts"]
    if not {"releveu", "propunere"} <= {plain(l["subset"]) for l in ls}:
        return res(0, [], "", status="unverified", why="Nincs RELEVEU és PROPUNERE rész a tervkönyvben.")
    proposed = lambda l: plain(l["subset"]) == "propunere" or "propunere" in words(l["name"])
    fits = {"": lambda l: True, "existing": lambda l: not proposed(l), "propunere": proposed, "releveu": lambda l: plain(l["subset"]) == "releveu"}
    hits = [f"nincs {label}" for part, names, label in REQUIRED if not any(fits[part](l) and words(l["name"]) & set(names) for l in ls)]
    return res(len(REQUIRED), hits, "a lapok címe és része; meglévő épület átalakítására", "Csak belső munkánál a tető és a homlokzat elhagyható.",
               norm="required_sheets", severity="ask")


TITLE_WORDS = """acces acoperis anexa balustrada caramida casa clasa copertina cota demisol demolare desfiintare detaliu detalii est etaj etapa executie existent existenta
exterior exterioara exterioare extindere fatada fatade fatadei fereastra ferestre fundatie fundatii garaj general generala generale gard imprejmuire incadrare interior interioara interioare
invelitoare invelitor invelitorii locuinta mansarda mansardei mobila mobilier nivel nord organizare parcare parter pergola perspectiva perspective pivnita pivnite plan planuri planseu
poze poarta propunere propus propusa releveu relevante sarpanta santier scara scarii sectiune sectiuni situatie soclu subsol sud sura tablou tamplarie terasa trotuar usa usi vest zona""".split()


@rule("S11", "sheets", "Elírás a lap címében")
def r_typo(m):
    hits = []
    for l in m.s["layouts"]:
        t = plain(l["name"])
        for w in sorted(words(t)):
            near = difflib.get_close_matches(w, TITLE_WORDS, 1, .8) if len(w) > 4 and w not in TITLE_WORDS else []
            if near:
                hits.append(f"{l['number']} {l['name']}: „{w}”, talán „{near[0]}”")
        x = re.match(r"plan ([a-z]{1,3}) (incadrare|situatie|demolare)", t)
        if x and x[1] != "de":
            hits.append(f"{l['number']} {l['name']}: „{x[1]}” a „de” helyén")
    return res(len(m.s["layouts"]), hits, "a cím szavai a szokásos lapcímek szavaihoz mérve, ékezet nélkül", "A cím a pecsétre és a lapjegyzékbe is bekerül.", severity="ask")


@rule("S12", "sheets", "Üres projektadat")
def r_info(m):
    f = m.s.get("project_info")
    if f is None:
        return res(0, [], "", status="unverified", why="A projektadatok nem olvashatók ki, vagy régi a kiolvasás.")
    return res(len(f), [INFO_FIELDS[k] for k, full in f.items() if not full], "Project Info mezők; a tartalmuk nem kerül a jelentésbe",
               "Ilyenkor a pecsét szövegét laponként írják, ezért a cím vagy a szám laponként eltérhet.", severity="ask")


@rule("S13", "sheets", "Alapértéken hagyott földrajzi hely")
def r_place(m):
    g = m.s.get("geo")
    if g is None:
        return res(0, [], "", status="unverified", why="A földrajzi hely nem olvasható ki, vagy régi a kiolvasás.")
    hits = []
    if all(abs(a - b) < 1e-4 for a, b in zip((g["latitude"], g["longitude"]), DEFAULT_PLACE)):
        hits.append("a hely az Archicad kezdőértéke (Budapest), ezért a benapozás is téves")
    if not g["altitude"] and not g["elevation"]:
        hits.append("a ±0,00 abszolút magassága nincs megadva")
    if not g["crs"]:
        hits.append("nincs vetületi rendszer (Stereo 70)")
    return res(3, hits, "Project Location és Survey Point", "A törvény a rajzra kéri az abszolút szintet és a Stereo 70 rendszert, nem a modellre: a lapot is nézd meg.",
               norm="site_plan_base", severity="ask")


# ---------------------------------------------------------------- normative rules
@rule("N01", "norms", "Keskeny lépcső")
def r_stair_width(m):
    a, b = m.limits["stair_width_main_m"]["value"], m.limits["stair_width_secondary_m"]["value"]
    s, hits = m.of("Stair"), []
    for x in s:
        w = x["details"]["flightWidth"]
        if w < b - .0005:
            hits.append(f"{m.tag(x)}, {x['details']['stepNum']} fok: {w:.2f} m")
        elif w < a - .0005:
            hits.append(f"{m.tag(x)}: {w:.2f} m, főlépcsőnek kevés")
    return res(len(s), hits, f"karszélesség; főlépcső {a:.2f} m, mellék {b:.2f} m; a korlát helye nincs levonva", norm="stair_width_main_m")


@rule("N02", "norms", "Magas fellépő")
def r_riser(m):
    lim, s = m.limits["stair_riser_max_m"]["value"], m.of("Stair")
    return res(len(s), [f"{m.tag(x)}: {x['details']['riserHeight'] * 100:.1f} cm" for x in s if x["details"]["riserHeight"] > lim + .0005],
               f"fellépő, határ {lim * 100:.1f} cm", norm="stair_riser_max_m")


@rule("N03", "norms", "A lépcsőképlet nem teljesül")
def r_formula(m):
    lo, hi = m.limits["stair_formula_min_m"]["value"], m.limits["stair_formula_max_m"]["value"]
    s = m.of("Stair")
    k = [x for x in s if x["details"].get("treadDepth")]
    v = lambda x: 2 * x["details"]["riserHeight"] + x["details"]["treadDepth"]
    return res(len(k), [f"{m.tag(x)}: {v(x) * 100:.1f} cm" for x in k if not lo - .0005 <= v(x) <= hi + .0005],
               f"2 × fellépő + belépő; {len(s) - len(k)} lépcső belépője nem olvasható ki", norm="stair_formula_min_m",
               status="unverified" if s and not k else None)


ROOMS = ("camera", "dormitor", "living", "sufragerie", "salon", "birou", "cabinet", "atelier", "mezanin")
KITCHENS = ("bucatarie",)


def is_room(z):
    return any(plain(z["details"].get("name", "")).startswith(r) for r in ROOMS)


def proposal(m, zs):
    return [z for z in zs if m.split is None or m.zone_part(z) == "javaslat"]


@rule("N04", "norms", "Kis alapterületű szoba vagy konyha")
def r_room_area(m):
    hits, n = [], 0
    for z in proposal(m, m.of("Zone")):
        a = number((z.get("props") or {}).get("measured"))
        kind = "kitchen_area_m2" if plain(z["details"].get("name", "")).startswith(KITCHENS) else "room_area_m2" if is_room(z) else None
        if kind is None or a is None or a < .05:
            continue
        n += 1
        if a < m.limits[kind]["value"]:
            hits.append(f"{m.zone_name(z)}: {a:.1f} m², előírás {m.limits[kind]['value']:.0f} m²")
    return res(n, hits, "Measured Area; a szoba a neve alapján számít szobának", "Ha nem lakószoba, a nevét kell javítani.", norm="room_area_m2", severity="ask")


def clear_heights(m, z):
    """Clear heights between slabs at sample points; None where no slab is above."""
    level = m.levels[z["floor"]]
    slabs = [s["details"] for s in m.of("Slab")]
    pts = [p for p in grid(box(z["details"]["polygonOutline"]), 12)[0] if covers(p, z["details"])]
    out = []
    for p in pts:
        here = [(s["zCoordinate"] + s.get("offsetFromTop", 0), s["thickness"]) for s in slabs if covers(p, s)]
        floors = [t for t, _ in here if level - .6 <= t <= level + .6]
        base = max(floors) if floors else None
        if base is None:
            out.append(None)
            continue
        above = [t - k for t, k in here if t - k > base + 1.2]
        out.append(min(above) - base if above and min(above) - base < 4.5 else None)
    return out


@rule("N05", "norms", "Alacsony helyiség")
def r_height(m):
    lim, hits, n, skip = m.limits["room_height_m"]["value"], [], 0, []
    for z in proposal(m, m.of("Zone")):
        if not is_room(z) or (number((z.get("props") or {}).get("measured")) or 0) < .05:
            continue
        h = clear_heights(m, z)
        got = [x for x in h if x is not None]
        if not h or len(got) < .5 * len(h):
            skip.append(m.zone_name(z))
            continue
        n += 1
        low = [round(x, 2) for x in got if x < lim - .005]
        if len(low) >= .1 * len(h):  # below 10% it is a local beam casing or step, not the room height
            typical, times = collections.Counter(low).most_common(1)[0]
            hits.append(f"{m.zone_name(z)}: {typical:.2f} m (a pontok {100 * times / len(h):.0f}%-án); előírás alatt összesen {100 * len(low) / len(h):.0f}%")
    return res(n, hits, "padlófödém teteje és a fölötte lévő födém alja között, álmennyezet és gerenda nélkül"
               + (f"; nem mérhető (nincs födém fölötte vagy alatta): {', '.join(skip)}" if skip else ""),
               "Tetőtérben és galérián kivétel lehet.", norm="room_height_m", severity="ask", status="unverified" if skip and not n else None)


# ---------------------------------------------------------------- running and reporting
def without(snap, area):
    """The snapshot without the elements inside area (x0, y0, x1, y1). Openings follow their wall."""
    def spot(x):
        d = x.get("details", {})
        p = d.get("begCoordinate") or d.get("stampPosition") or d.get("origin") or next(
            (d[k][0] for k in ("polygonOutline", "baseLinePoints", "referenceLine") if isinstance(d.get(k), list) and d[k]), None)
        return p if isinstance(p, dict) and "x" in p else None
    gone = {x["guid"] for x in snap["elements"] if (q := spot(x)) and area[0] <= q["x"] <= area[2] and area[1] <= q["y"] <= area[3]}
    owner = lambda x: ((x.get("details") or {}).get("ownerElementId") or {}).get("guid")
    return {**snap, "elements": [x for x in snap["elements"] if x["guid"] not in gone and owner(x) not in gone]}


def check(snap, limits, split_y=None, parts=("felmérés", "javaslat"), split_x=None):
    m, out = Model(snap, limits, split_y, parts, split_x), []
    for rid, group, title, f in RULES:
        try:
            r = f(m)
        except Exception as e:  # a broken rule is reported, never counted as clear
            r = res(0, [], "", status="error", why=f"{type(e).__name__}: {e}")
        out.append({"rule": rid, "group": group, "title": title, **r})
    return out


STATUS = {"official": "hivatalos szövegből", "copy": "nem hivatalos másolatból", "secondary": "másodforrásból"}
NOT_CHECKED = ["statika, tűzvédelem, gépészet és energetika", "kóták, feliratok és vonalak a lapokon", "beépítési mutatók és az urbanisztikai bizonylat feltételei",
               "természetes fény és szellőzés", "tető alatti belmagasság", "hogy egy üres lap tényleg kell-e"]


def comma(s):
    return re.sub(r"(?<=\d)\.(?=\d)", ",", s)


def report(snap, results, limits, top=8):
    L = [f"# Modellellenőrzés: {snap.get('project')}", "",
         f"Kiolvasva: {snap['taken'].replace('T', ' ')}. Elemek száma: {len(snap['elements'])}. Az ellenőrzés csak olvasott, a modellt nem módosította.", "",
         "Ez a lista eltéréseket mutat. Nem mondja ki, hogy a terv megfelel: azt az építész és a szakági ellenőr dönti el.", ""]
    bad = [e for e in snap["elements"] if "error" in e]
    if bad or snap.get("read_errors"):
        L += [f"**Nem olvasható:** {len(bad)} elem. {'; '.join(snap.get('read_errors', []))}", ""]
    heads = {"sheets": "Tervlapok", "norms": "Román előírások", "model": "Modell"}
    for g, h in heads.items():
        L += [f"## {h}", ""]
        rows = [r for r in results if r["group"] == g and r["status"] == "finding"]
        for r in rows:
            L.append(f"### {r['rule']} {r['title']}" + (" (kérdés az építésznek)" if r["severity"] == "ask" else ""))
            L.append("")
            L += ["- " + comma(x) for x in r["hits"][:top]]
            if len(r["hits"]) > top:
                L.append(f"- és még {len(r['hits']) - top} (a teljes lista a JSON-ban)")
            L += ["", f"Vizsgálva: {r['checked']}. Módszer: {comma(r['method'])}." + (f" {r['why']}" if r["why"] else "")]
            if r["norm"]:
                n = limits[r["norm"]]
                L.append(f"Forrás: [{n['source']}]({n['url']}), {STATUS[n['status']]}, ellenőrizve {limits['checked_on']}. {n.get('note', '')}".rstrip())
            L.append("")
        if not rows:
            L += ["Nem találtam eltérést.", ""]
    clear = [r for r in results if r["status"] == "clear"]
    open_ = [r for r in results if r["status"] in ("unverified", "error", "nothing_to_check")]
    L += ["## Nem jelzett eltérést", ""] + ([f"- {r['rule']} {r['title']} ({r['checked']} vizsgálva)" for r in clear] or ["- egyik szabály sem"])
    L += ["", "## Nem tudtam eldönteni", ""] + ([f"- {r['rule']} {r['title']}: {r['why'] or 'nem volt mit vizsgálni'}" for r in open_] or ["- nincs ilyen"])
    L += ["", "## Amit ez a program nem ellenőriz", ""] + [f"- {x}" for x in NOT_CHECKED]
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["collect", "check", "run"])
    p.add_argument("--out", required=True, help="output folder, outside this repository")
    p.add_argument("--snapshot", help="snapshot file for check (default: <out>/snapshot.json)")
    p.add_argument("--port", type=int, default=19723)
    side = p.add_mutually_exclusive_group()
    side.add_argument("--split-y", type=float, help="survey model lies below this y, proposal above it")
    side.add_argument("--split-x", type=float, help="survey model lies left of this x, proposal right of it")
    p.add_argument("--swap", action="store_true", help="with --split-x or --split-y: the survey is on the other side (above, or right)")
    p.add_argument("--without", help="leave out a leftover building: x0,y0,x1,y1 in metres (write it as --without=-5,0,20,9)")
    p.add_argument("--limits", default=os.path.join(HERE, "limits.json"))
    a = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # a Windows console may not print Hungarian letters
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(a.out, exist_ok=True)
    path = a.snapshot or os.path.join(a.out, "snapshot.json")
    if a.mode != "check":
        try:
            snap = collect(Archicad(a.port))
        except ReadError as e:
            sys.exit(f"Nem tudtam olvasni a modellt: {e}\nNyitva van az Archicad és a projekt, és nincs előtte párbeszédablak?")
        json.dump(snap, open(path, "w", encoding="utf8"), ensure_ascii=False)
    if a.mode != "collect":
        snap, limits = json.load(open(path, encoding="utf8")), json.load(open(a.limits, encoding="utf8"))
        if a.without:
            before = len(snap["elements"])
            snap = without(snap, [float(v) for v in a.without.split(",")])
            print(f"left out: {before - len(snap['elements'])} elements in {a.without}")
        results = check(snap, limits, a.split_y, ("javaslat", "felmérés") if a.swap else ("felmérés", "javaslat"), a.split_x)
        json.dump(results, open(os.path.join(a.out, "findings.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
        open(os.path.join(a.out, "report.md"), "w", encoding="utf8").write(report(snap, results, limits))
        for r in results:
            print(f"{r['rule']} {r['status']:16} {len(r['hits']):3}/{r['checked']:<4} {r['title']}")
        hint = split_hint(Model(snap, limits, a.split_y, split_x=a.split_x))
        if hint:
            print(f"hint: the file holds a survey and a moved copy of it. Run again with {hint}")
        print("report:", os.path.join(a.out, "report.md"))


if __name__ == "__main__":
    main()
