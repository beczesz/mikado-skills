#!/usr/bin/env python3
"""Check records that were read from permit papers: fields, expiry, private data, a second reading, and each other.

Read only. A record is one JSON file per act; record-format.md describes the fields.
Usage: check_record.py RECORD.json [RECORD.json ...] [--pages DIR] [--today YYYY-MM-DD] [--project]
  --pages    the output folder of prepare_pages.py; every value is looked up in its text (the second reading)
  --project  all records belong to one project: compare them with each other and with the certificate
"""
import argparse
import calendar
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

MONTHS = "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie".split()
TYPES = {"certificate", "approval", "registration", "land_register", "study", "application", "request", "other"}
OUTCOMES = {"favourable", "favourable_with_conditions", "not_needed", "refused", "information", None}
NEEDED = ("file", "type", "kind", "issuer", "number", "date", "object")
NEEDED_APPLICATION = ("file", "type", "kind", "object")
PRIVATE = [("bank account", re.compile(r"\bRO\d{2}\s?[A-Z]{4}", re.I)),
           ("telephone number", re.compile(r"(?<!\d)(?:\+?40|0)7\d{2}[ .-]?\d{3}[ .-]?\d{3}(?!\d)"))]


def has_personal_number(text):
    """13 digits alone are not enough: the case numbers of the power company look the same. Date and check digit decide."""
    for n in re.findall(r"(?<!\d)[1-9]\d{12}(?!\d)", text):
        control = sum(int(a) * int(b) for a, b in zip(n, "279146358279")) % 11
        if 1 <= int(n[3:5]) <= 12 and 1 <= int(n[5:7]) <= 31 and int(n[12]) == (1 if control == 10 else control):
            return True
    return False


def plain(text):
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def add_months(day, months):
    y, m = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(y, m + 1, min(day.day, calendar.monthrange(y, m + 1)[1]))


def parse(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def expiry(rec):
    """Date of expiry, or None when the paper does not state one."""
    v = rec.get("validity") or {}
    if v.get("until"):
        return parse(v["until"])
    start = parse(rec.get("date"))
    return add_months(start, v["months"]) if v.get("months") and start else None


def date_forms(value):
    d = parse(value)
    if not d:
        return [str(value)]
    return [f"{a}{s}{b}{s}{d.year}" for s in "./- " for a in {f"{d.day:02}", str(d.day)}
            for b in {f"{d.month:02}", str(d.month)}] + [value, f"{d.month}/{d.day}/{d.year}", f"{d.day} {MONTHS[d.month - 1]} {d.year}"]


def in_text(value, text, is_date=False):
    text = re.sub(r"\s+", " ", text)
    if is_date:
        return any(re.search(rf"(?<!\d){re.escape(f)}(?!\d)", text, re.I) for f in date_forms(value))
    if isinstance(value, (int, float)):
        whole = f"{value:g}"
        forms = {whole, whole.replace(".", ","), f"{value:.2f}", f"{value:.2f}".replace(".", ",")}
        if float(value).is_integer() and value >= 1000:
            n = int(value)
            forms |= {f"{n // 1000}.{n % 1000:03}", f"{n // 1000} {n % 1000:03}"}
        return any(re.search(rf"(?<![\d]){re.escape(f)}(?![\d])", text) for f in forms)
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(plain(value))}(?![a-z0-9])", plain(text)))


def values(rec):
    """The values that must be right: (name, value, is it a date)."""
    prop, lim, val, ref, oar = (rec.get(k) or {} for k in ("property", "limits", "validity", "certificate", "oar"))
    rows = [("number", rec.get("number"), False), ("date", rec.get("date"), True),
            ("property.land_register", prop.get("land_register"), False), ("property.area_sqm", prop.get("area_sqm"), False),
            ("property.house_number", prop.get("house_number"), False),
            ("limits.pot_max", lim.get("pot_max"), False), ("limits.cut_max", lim.get("cut_max"), False),
            ("validity.months", val.get("months"), False), ("validity.until", val.get("until"), True),
            ("certificate.number", ref.get("number"), False), ("certificate.date", ref.get("date"), True),
            ("oar.number", oar.get("number"), False), ("oar.date", oar.get("date"), True)]
    return [r for r in rows if r[1] not in (None, "")]


def check(rec, text=None, today=None):
    errors, look = [], []
    for k in NEEDED_APPLICATION if rec.get("type") in ("application", "request") else NEEDED:
        if not rec.get(k):
            (look if k in rec.get("unsure", {}) else errors).append(f"{k} is empty")
    if rec.get("type") not in TYPES:
        errors.append(f"type is not one of {sorted(TYPES)}")
    if rec.get("outcome") not in OUTCOMES:
        errors.append(f"outcome is not one of {sorted(o for o in OUTCOMES if o)}")
    if rec.get("date") and not parse(rec["date"]):
        errors.append("date is not YYYY-MM-DD")
    dump = json.dumps({k: v for k, v in rec.items() if k != "sha256"}, ensure_ascii=False)
    errors += [f"private data in the record: {name}" for name, rx in PRIVATE if rx.search(dump)]
    if has_personal_number(dump):
        errors.append("private data in the record: personal number")
    if rec.get("type") == "certificate":
        if not rec.get("requires"):
            errors.append("a certificate without the list of required papers")
        if not (rec.get("validity") or {}).get("months"):
            look.append("the certificate states no validity: look for a corrected copy")
        if not (rec.get("limits") or {}).get("height_regimes"):
            look.append("no permitted storeys")
    for k, why in (rec.get("unsure") or {}).items():
        look.append(f"{k}: marked unsure ({why})")
    if text is not None:
        written = set(rec.get("handwritten") or [])
        for name, value, is_date in values(rec):
            if name in written:
                look.append(f"{name} = {value}: handwritten, confirm it from another paper")
            elif not in_text(value, text, is_date):
                look.append(f"{name} = {value}: not in the second reading, look at the page again")
    end = expiry(rec)
    if end and today and end < today:
        look.append(f"expired on {end}")
    return errors, look


def compare(recs, today=None):
    """Findings between the papers of one project, and which handwritten values another paper confirms."""
    out, confirmed = [], []
    certs = [r for r in recs if r["type"] == "certificate"]
    if len({(c["number"], c["date"]) for c in certs}) > 1:
        out.append("more than one certificate: name the one in force")
    cert = max(certs, key=lambda c: (c["date"], bool((c.get("validity") or {}).get("months")))) if certs else None
    if cert:
        for r in recs:
            ref = r.get("certificate") or {}
            for k in ("number", "date"):
                if ref.get(k) and str(ref[k]) != str(cert[k]):
                    out.append(f"{r['file']}: quotes certificate {k} {ref[k]}, the certificate says {cert[k]}")
                elif ref.get(k) and k in (cert.get("handwritten") or []):
                    confirmed.append(f"certificate {k} {cert[k]}: confirmed by {r['file']}")
        have = {c for r in recs if r["type"] not in ("certificate", "application", "request") and r.get("outcome") != "refused" for c in r.get("covers", [])}
        asked = {c: r for r in recs if r["type"] == "request" for c in r.get("covers", [])}
        for q in cert.get("requires", []):
            if q not in have and q in asked:
                out.append(f"requested, no answer read: {q} (request dated {asked[q].get('date') or 'unknown'}, {asked[q]['file']})")
            elif q not in have:
                out.append(f"required, no paper read: {q}")
        for r in recs:
            if r["type"] == "application" and r.get("design_number") and str(r["design_number"]) == str(cert["number"]):
                out.append(f"{r['file']}: the design number {r['design_number']} is the number of the certificate")
        end = expiry(cert)
        for r in recs:
            e = expiry(r)
            if r is not cert and e and end and e < end:
                out.append(f"{r['file']}: expires {e}, before the certificate ({end})")
    registered = [r for r in recs if r["type"] == "registration" and "oar" in r.get("covers", [])]
    for r in recs:
        for k in ("number", "date"):
            quoted = (r.get("oar") or {}).get(k)
            if quoted and registered and quoted not in {o.get(k) for o in registered}:
                out.append(f"{r['file']}: quotes OAR {k} {quoted}, the OAR paper says {registered[-1].get(k)}")
    register = [r for r in recs if r["type"] == "land_register"]
    for k in ("land_register", "house_number", "area_sqm"):
        seen = {}
        for r in recs:
            v = (r.get("property") or {}).get(k)
            if v not in (None, ""):
                seen.setdefault(str(v), []).append(r["file"])
        if len(seen) > 1:
            out.append(f"{k} differs: " + "; ".join(f"{v} ({', '.join(f)})" for v, f in seen.items())
                       + "".join(f"; the land register says {v}" for v in {str((r.get('property') or {}).get(k)) for r in register} - {"None", ""}))
    return out, sorted(set(confirmed))


def page_text(rec, pages):
    index = json.loads((Path(pages) / "index.json").read_text(encoding="utf8"))
    for d in index:
        if rec.get("sha256") and d.get("sha256", "").startswith(rec["sha256"]):
            wanted = set(rec.get("pages") or [p["page"] for p in d["pages"]])
            files = [p.get("ocr") or p["path"] for p in d["pages"] if p["page"] in wanted and (p.get("ocr") or p["kind"] == "text")]
            return "\n".join(Path(f).read_text(encoding="utf8", errors="replace") for f in files)
    return None


def self_test():
    rec = {"file": "cu.pdf", "type": "certificate", "kind": "certificat de urbanism", "issuer": "Town", "number": "12",
           "date": "2024-02-29", "object": "House", "validity": {"months": 24}, "requires": ["water", "power"],
           "limits": {"height_regimes": ["P"], "pot_max": 30, "cut_max": 0.6}, "property": {"area_sqm": 1234, "house_number": "7"}}
    text = "Nr. 12 din 29.02.2024 teren 1.234 mp nr. 7 POT 30% CUT 0,6 valabil 24 luni"
    assert expiry(rec) == date(2026, 2, 28)
    assert add_months(date(2025, 8, 31), 6) == date(2026, 2, 28)
    assert check(rec, text) == ([], []), check(rec, text)
    assert "expired on 2026-02-28" in check(rec, text, date(2026, 3, 1))[1]
    assert in_text("2026-11-27", "din 27 Noiembrie 2026", True) and not in_text("2026-11-27", "din 27 octombrie 2026", True)
    assert any("cut_max" in x for x in check(rec, text.replace("0,6", "0,5"))[1])
    assert any("number = 12" in x for x in check(rec, text.replace("Nr. 12 ", "Nr. 112 "))[1])
    assert any("personal number" in x for x in check({**rec, "object": "1800101221144"})[0])
    assert not check({**rec, "object": "7050000000001"})[0]
    assert any("telephone" in x for x in check({**rec, "object": "0740 123 456"})[0])
    assert any("handwritten" in x for x in check({**rec, "handwritten": ["number"]}, text)[1])
    aviz = {"file": "w.pdf", "type": "approval", "date": "2024-05-01", "covers": ["water"], "validity": {"months": 12},
            "certificate": {"number": "12", "date": "2024-02-29"}, "property": {"house_number": "5"}}
    found, ok = compare([{**rec, "handwritten": ["number"]}, aviz])
    assert any("power" in x for x in found) and not any("paper read: water" in x for x in found)
    assert any("expires 2025-05-01" in x for x in found) and any("house_number differs" in x for x in found)
    assert ok == ["certificate number 12: confirmed by w.pdf"]
    found, _ = compare([rec, {**aviz, "certificate": {"number": "21"}}])
    assert any("quotes certificate number 21" in x for x in found)
    oar = {"file": "o.pdf", "type": "registration", "number": "1-22", "date": "2024-03-01", "covers": ["oar"]}
    form = {"file": "f.pdf", "type": "application", "kind": "cerere", "object": "House", "covers": ["power"],
            "oar": {"number": "1-33", "date": "2024-03-01"}, "property": {"house_number": "8"}}
    assert not check(form)[0]
    found, _ = compare([rec, oar, form])
    assert any("quotes OAR number 1-33" in x for x in found) and not any("OAR date" in x for x in found)
    assert any("house_number differs" in x for x in found) and any("paper read: power" in x for x in found)
    ask = {"file": "q.pdf", "type": "request", "kind": "cerere", "object": "House", "covers": ["power"], "date": "2024-04-02"}
    land = {"file": "cf.pdf", "type": "land_register", "property": {"house_number": "8"}}
    assert not check(ask)[0]
    found, _ = compare([rec, {**form, "design_number": "12"}, ask, land])
    assert any("requested, no answer read: power (request dated 2024-04-02" in x for x in found)
    assert not any("no paper read: power" in x for x in found) and any("design number 12 is the number of" in x for x in found)
    assert any("house_number differs" in x and x.endswith("the land register says 8") for x in found)
    print("self-test ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records", nargs="*")
    ap.add_argument("--pages")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--project", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        sys.exit()
    recs, bad = [], 0
    for path in a.records:
        rec = json.loads(Path(path).read_text(encoding="utf8"))
        recs.append(rec)
        text = page_text(rec, a.pages) if a.pages else None
        errors, look = check(rec, text, date.fromisoformat(a.today))
        bad += bool(errors)
        end = expiry(rec)
        print(f"{rec['file']} | {rec.get('number')} | {rec.get('date')} | expires {end or 'not stated'}")
        if a.pages and text is None:
            print("  NOTE   no second reading for this file")
        for e in errors:
            print("  ERROR ", e)
        for x in look:
            print("  LOOK  ", x)
    if a.project:
        found, ok = compare(recs, date.fromisoformat(a.today))
        print("--- project")
        for x in found:
            print("  FOUND ", x)
        for x in ok:
            print("  OK    ", x)
    sys.exit(1 if bad else 0)
