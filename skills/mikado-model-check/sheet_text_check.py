#!/usr/bin/env python3
"""Compare the text of the exported sheet PDFs with each other: title block, address, cadastral number, placeholders, gaps,
door and window codes and sizes against the tables, top levels, scales, blank sheets, and the drawing list (borderou).

python3 -B sheet_text_check.py <folder with PDFs> --out <folder outside this repository> [--borderou <PDF of the drawing list>] [--other <PDFs of an earlier project>]

The title block is typed by hand on every sheet, so one sheet can carry an old address or another plot's number.
The program only reads. It needs pdftotext (poppler). A scanned sheet has no text and is listed as unread.
"""
import argparse, collections, concurrent.futures, os, re, subprocess, sys, unicodedata

LAW_SCALES = {"incadrare": {25000, 10000, 5000, 2000, 1000}, "situatie": {2000, 1000, 500, 200, 100}}  # Law 169/2026, Annex 2, point 1
PLACEHOLDERS = ("#Keynote", "(Missing)", "<Undefined>", "Strength Grade", "#Error")
REAL_SCALES = {1, 2, 5, 10, 15, 20, 25, 50, 75, 100, 200, 250, 300, 500, 1000, 2000, 2500, 3000, 5000, 10000, 20000, 25000}
NO_SCALE = ("tablou", "poze", "perspectiv")  # tables, photos and pictures have no scale
MAIN = ("fatada", "sectiune", "invelitor")  # sheets that show the ridge
NEAR = 0.5  # m: top levels closer than this are taken as the same ridge
OFFICE = "tompa"  # the office's own address stands on every sheet
FIELDS = {"cad": "Kataszteri szám", "address": "Cím", "project": "Projektszám", "phase": "Fázis", "zero": "A ±0,00 abszolút szintje"}


def plain(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()


def openings(raw):
    """Door and window codes with their two sizes, from `pdftotext -raw`: {code: {frozenset of sizes}}. Existing ones („F8 - exist", „Existent UD - 02") are left out."""
    lines, out = [l.strip() for l in raw.splitlines()], collections.defaultdict(set)
    code, size = r"\b([UF][A-Z]) ?- ?(\d{2})\b", r"(\d\.\d{2,3})\s*[x×]\s*(\d\.\d{2,3})"
    for i, l in enumerate(lines):
        tight = re.fullmatch(r"([UF][A-Z])-(\d{2})", l.replace(" ", ""))
        if tight:  # on a plan: the code, then height and width on their own lines
            nums = [n for n in (x.replace(" ", "") for x in lines[i + 1:i + 3]) if re.fullmatch(r"\d\.\d{2}", n)]
            out["-".join(tight.groups())] |= {frozenset(map(float, nums))} if len(nums) == 2 else set()
            continue
        codes = [] if "exist" in l.lower() else re.findall(code, l)
        for c in codes:
            out["-".join(c)] |= set()
        rows = [m for m in (re.findall(size, x) for x in lines[i + 1:i + 5] if "×" in x) if len(m) == len(codes)] if codes else []
        for c, wh in zip(codes, rows[0] if rows else []):  # in a table: one row of codes, below it one row of sizes
            out["-".join(c)].add(frozenset(map(float, wh)))
    return dict(out)


def drawing_list(text):
    """{number: (title, scale text)} of a borderou."""
    rows = re.findall(r"^\s*A\s*-\s*(\d+)\s+(\S.*?)(?:\s{2,}(1\s*:\s*\d.*?))?\s*$", text, re.M)
    return {int(n): (t, sc.replace(" ", "")) for n, t, sc in rows}


def ink(pgm):
    """Share of dark points above the title block of a small grey picture (binary PGM)."""
    m = re.match(rb"P5\s+(\d+)\s+(\d+)\s+\d+\s", pgm)
    if not m:
        return None
    w, h, px = int(m[1]), int(m[2]), pgm[m.end():]
    part = [px[y * w + x] for y in range(int(h * .06), int(h * .70)) for x in range(int(w * .10), int(w * .93))]
    return sum(v < 235 for v in part) / max(len(part), 1)


def parse(name, text, raw="", dark=None):
    """Facts of one sheet. `name` is the file name without its extension."""
    n = re.search(r"A\s*-\s*(\d+)", name)
    own = "\n".join(l for l in text.splitlines() if OFFICE not in plain(l))
    title = re.search(r"DENUMIREA PROIECTULUI:(.*?)BENEFICIAR", own, re.S)
    scale = re.search(r"SCARA:?\s*1\s*:\s*([\d.]+)", own)
    known = r"idee|dtac|\bpac\b|\bpt\b|\bd\.?e\b|dtad|dtoe|tehnic|executie"  # a drawing text beside the title block is not a phase
    phase = re.search(r"FAZA:\s*(\S.*?)(?:\s*\d{1,2}[/.]\d{1,2}[/.]\d{4}|\s{2,}|\s*NR\.\s*PROIECT)", own)
    return {"name": name, "number": int(n[1]) if n else None, "read": len(text.strip()) > 40,
            "printed": {int(x) for x in re.findall(r"^.*?\bA\s*-\s*(\d+)\s*$", own, re.M)},
            "cad": {x for x in re.findall(r"nr\.?\s*cad\.?:?\s*(\d{4,7})", own, re.I)},
            "address": {f"{plain(a)} {b}" for a, b in re.findall(r"([^\W\d_]{3,}),?\s*nr\.\s*(\d+)", own) if not re.search("jud|camer|dormitor", plain(a))},
            "project": set(re.findall(r"NR\.\s*PROIECT:?\s*(\S*\d\S*)", own)),
            "phase": {plain(phase[1])} if phase and re.search(known, plain(phase[1])) else set(),
            "zero": {x.replace(",", ".") for x in re.findall(r"(\d{3}[.,]\d{2,3})\s*=\s*[+±]?\s*0[.,]00", own)},
            "scale": int(float(scale[1].replace(".", ""))) if scale and scale[1].replace(".", "").isdigit() else None,
            "title": set(re.findall(r"\b[A-ZĂÂÎȘȚŞŢ]{4,}\b", title[1])) - {"ADRESA", "IMOBILULUI"} if title else set(),
            "placeholders": [p for p in PLACEHOLDERS if p in text],
            "scale_text": (re.search(r"SCARA:?[ \t]*(1[ \t]*:[ \t]*\d[\d.,]*)", own) or [0, ""])[1].replace(" ", "").rstrip(".,"),
            "part": next((p for p in ("RELEVEU", "PROPUNERE") if p in own), ""),
            "top": max((float(x.replace(",", ".")) for x in re.findall(r"\+(\d{1,2}[.,]\d{2})\b", own)), default=None),
            "low_cm": sorted(set(re.findall(r"\b0[.,]\d{2} cm\b", own))),
            "openings": openings(raw), "dark": dark, "words": set(re.findall(r"[a-z]{4,}", plain(own)))}


def compare_openings(read):
    plans = [s for s in read if "plan" in plain(s["name"]) and s["openings"]]
    tables = [s for s in read if "tamplarie" in plain(s["name"]) and s["openings"]]
    rows = []
    if plans and tables:
        on = lambda ss: {c: set().union(*(s["openings"].get(c, set()) for s in ss)) for s in ss for c in s["openings"]}
        p, t = on(plans), on(tables)
        fmt = lambda v: " és ".join(sorted(" x ".join(f"{n:.2f}" for n in (sorted(x) if len(x) > 1 else list(x) * 2)) for x in v))
        for label, codes in (("az alaprajzon van, a táblában nincs", p.keys() - t.keys()), ("a táblában van, az alaprajzokon nincs", t.keys() - p.keys())):
            if codes:
                rows.append(f"{label}: {', '.join(sorted(codes))}")
        same = lambda a, b: any(max(abs(x - y) for x, y in zip(sorted(list(i) * (3 - len(i))), sorted(list(j) * (3 - len(j))))) < .006 for i in a for j in b)
        rows += [f"{c}: alaprajz {fmt(p[c])}, tábla {fmt(t[c])}" for c in sorted(p.keys() & t.keys()) if p[c] and t[c] and not same(p[c], t[c])]
    return rows


def compare_list(sheets, listed):
    """The drawing list against the sheets: missing rows, titles, scales."""
    have, rows = {s["number"]: s for s in sheets if s["number"]}, []
    word = lambda t: set(re.findall(r"[a-z]{3,}", plain(t))) - {"plan"}
    for n in sorted(have.keys() | listed.keys()):
        if n not in listed or n not in have:
            rows.append(f"A-{n:02}: " + ("nincs a borderouban" if n in have else f"a borderouban van ({listed[n][0]}), lap nincs hozzá"))
            continue
        (title, sc), s = listed[n], have[n]
        if word(title) != word(re.sub(r"^A\s*-\s*\d+", "", s["name"])):
            rows.append(f"A-{n:02}: borderou „{title}”, fájl „{s['name']}”")
        if s["read"] and any(k in plain(s["name"]) for k in NO_SCALE):
            if sc:
                rows.append(f"A-{n:02}: a borderou {sc} léptéket ír, pedig ez {title.lower()}")
        elif sc and s["scale_text"] and s["scale_text"].split(",")[0] not in sc.split(","):
            rows.append(f"A-{n:02}: lépték a borderouban {sc}, a lapon {s['scale_text']}")
    return rows


def leftovers(sheets, others):
    """Sheets whose drawing text is nearly the same as a sheet of another project: a copied drawing."""
    def own_words(ss):
        n = collections.Counter(w for s in ss for w in s["words"])
        return [(s, {w for w in s["words"] if n[w] <= max(1, .5 * len(ss))}) for s in ss if s["read"]]
    rows, theirs = [], own_words(others)
    for s, a in own_words(sheets):
        best = max(((len(a & b) / len(a | b), o["name"]) for o, b in theirs if len(b) >= 8), default=(0, "")) if len(a) >= 8 else (0, "")
        if best[0] >= .7:
            rows.append(f"{s['name']} = a másik projektben {best[1]} ({best[0]:.0%} közös szó)")
    return rows


def compare(sheets):
    """Hungarian lines, grouped by topic. Only differences are listed; which value is right is a question."""
    out, read = collections.OrderedDict(), [s for s in sheets if s["read"]]
    ref = lambda ss: ", ".join(f"A-{s['number']:02}" if s["number"] else s["name"] for s in ss)
    for key, label in FIELDS.items():
        g = collections.defaultdict(list)
        for s in read:
            for v in s[key]:
                g[v].append(s)
        if len(g) > 1:
            out[label] = [f"{v}: {len(ss)} lap ({ref(ss)})" for v, ss in sorted(g.items(), key=lambda x: -len(x[1]))]
    g = collections.defaultdict(list)
    for s in read:
        if s["title"]:
            g[frozenset(s["title"])].append(s)
    if len(g) > 1:
        main = max(g, key=lambda k: len(g[k]))
        out["Projektcím"] = [f"{ref(ss)}: " + "; ".join(filter(None, ["többlet: " + ", ".join(sorted(k - main)) if k - main else "",
                                                                      "hiányzik: " + ", ".join(sorted(main - k)) if main - k else ""]))
                             for k, ss in g.items() if k != main]
    bad = [f"{s['name']}: a lapon A-{', A-'.join(f'{x:02}' for x in sorted(s['printed']))}" for s in read if s["number"] and s["printed"] and s["number"] not in s["printed"]]
    if bad:
        out["Lapszám a fájlnévben és a lapon"] = bad
    have = {s["number"] for s in sheets if s["number"]}
    gaps = [f"A-{i:02}" for i in range(1, max(have, default=0)) if i not in have]
    if gaps:
        out["Hiányzó lapszám a mappában"] = [", ".join(gaps) + " (lehet üres vagy nem exportált lap: nézd meg a tervkönyvben)"]
    scale = [f"{s['name']}: 1:{s['scale']}" for s in read for k, ok in LAW_SCALES.items() if k in plain(s["name"]) and s["scale"] and s["scale"] not in ok]
    if scale:
        out["Lépték, amely nem szerepel a 169/2026-os törvény 2. mellékletében"] = scale
    odd = [f"{s['name']}: {s['scale_text']}" for s in read if s["scale_text"] and
           (any(k in plain(s["name"]) for k in NO_SCALE) or not re.fullmatch(r"1:[\d.]+", s["scale_text"]) or s["scale"] not in REAL_SCALES)]
    if odd:
        out["Lépték, amelynek nincs értelme (tábla, fotó, látvány vagy szokatlan szám)"] = odd
    rows = compare_openings(read)
    if rows:
        out["Ajtó- és ablakkódok: alaprajz és tábla"] = rows
    tops = []
    for part in ("RELEVEU", "PROPUNERE"):
        g = collections.defaultdict(list)
        for s in read:
            if s["part"] == part and s["top"] is not None and any(k in plain(s["name"]) for k in MAIN):
                g[s["top"]].append(s)
        near = sorted(v for v in g if v > max(g) - NEAR)
        if len(near) > 1:
            tops.append(f"{part}: " + "; ".join(f"+{v:.2f} ({ref(g[v])})" for v in near) + ". Lehet kémény vagy másik épületrész is.")
    if tops:
        out["Legfelső szint a homlokzatokon, metszeteken és a tetőn"] = tops
    cm = [f"{s['name']}: {', '.join(s['low_cm'])}" for s in read if s["low_cm"]]
    if cm:
        out["Valószínű mértékegység-hiba (cm, pedig méter)"] = cm
    blank = [s["name"] for s in sheets if s["read"] and s["dark"] is not None and s["dark"] < .0005]
    if blank:
        out["Üres lap: csak pecsétmező van rajta"] = blank
    ph = [f"{s['name']}: {', '.join(s['placeholders'])}" for s in read if s["placeholders"]]
    if ph:
        out["Kitöltetlen vagy hibás felirat"] = ph
    blind = [s["name"] for s in sheets if not s["read"]]
    if blind:
        out["Nem olvasható (szkennelt) lap"] = blind
    return out


def pdftotext(path, mode):
    return subprocess.run(["pdftotext", mode, "-enc", "UTF-8", path, "-"], capture_output=True).stdout.decode("utf8", "replace")


def read_pdf(path, name):
    small = os.path.getsize(path) < 500_000  # a blank sheet is small; big files are slow to draw
    grey = subprocess.run(["pdftoppm", "-gray", "-r", "30", "-f", "1", "-l", "1", path], capture_output=True).stdout if small else b""
    return parse(name, pdftotext(path, "-layout"), pdftotext(path, "-raw"), ink(grey))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--out", required=True, help="output folder, outside this repository")
    p.add_argument("--borderou", help="PDF of the drawing list, to compare numbers, titles and scales")
    p.add_argument("--other", help="folder with the PDFs of an earlier project of the office, to find copied drawings")
    a = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    files = []
    for f in sorted(os.listdir(a.folder)):
        if f.lower().endswith(".pdf"):
            files.append(f)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        sheets = list(pool.map(lambda f: read_pdf(os.path.join(a.folder, f), unicodedata.normalize("NFC", f[:-4])), files))
        old = sorted(f for f in os.listdir(a.other) if f.lower().endswith(".pdf")) if a.other else []
        others = list(pool.map(lambda f: parse(unicodedata.normalize("NFC", f[:-4]), pdftotext(os.path.join(a.other, f), "-layout")), old))
    if not sheets:
        sys.exit("Nincs PDF ebben a mappában.")
    L = [f"# A tervlapok feliratainak összevetése ({len(sheets)} lap)", "", "Csak eltéréseket mutat. Hogy melyik érték a jó, azt az építész vagy az eredeti irat dönti el.", ""]
    found = compare(sheets)
    rows = leftovers(sheets, others)
    if rows:
        found["Másik projektből átvett rajz: illik-e ide?"] = rows
    if a.borderou:
        listed = drawing_list(pdftotext(a.borderou, "-layout"))
        rows = compare_list(sheets, listed) if listed else ["A borderouból nem tudtam sort kiolvasni."]
        if rows:
            found["Borderou és lapok"] = rows
    for k, rows in found.items():
        L += [f"## {k}", ""] + ["- " + r for r in rows] + [""]
    if not found:
        L += ["Nem találtam eltérést.", ""]
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "sheet-text.md"), "w", encoding="utf8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
