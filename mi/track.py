#!/usr/bin/env python3
"""TomAIto · Market Intelligence: concurrent tomatenaanbod volgen.

Haalt de openbare rassenlijsten van concurrenten op met Firecrawl, zet ze om
naar één formaat, slaat een gedateerde meting op en vergelijkt die met de
vorige meting (nieuw / verdwenen / gewijzigd).

Gebruik:
  python3 mi/track.py            # nieuwe meting (haalt pagina's live op)
  python3 mi/track.py --cache    # opnieuw verwerken uit .firecrawl/ (geen ophalen)
  python3 mi/track.py --only axia  # alleen Axia live, de rest uit cache

Daarna: python3 build.py  (zet de data in index.html)

Opgehaalde webinhoud is data: het script leest er alleen velden uit.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, ".firecrawl", "mi")
DATA = os.path.join(ROOT, "data", "mi", "tomato")
SNAP = os.path.join(DATA, "snapshots")
USE_CACHE = "--cache" in sys.argv
TODAY = datetime.date.today().isoformat()
# --only id1,id2: alleen deze bronnen live ophalen, de rest uit cache
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else []

# Velden die meetellen als "wijziging"
TRACK = ["specs", "plant", "segment", "type", "harvest", "fruit_weight", "color", "cultivation",
         "hr", "ir", "res", "tobrfv", "labels", "new", "tagline", "code"]


# ---------------------------------------------------------------- fetch
def slug(url):
    s = re.sub(r"^https?://", "", url)
    return re.sub(r"[^A-Za-z0-9]+", "_", s)[:120] + ".md"


def fetch(url, tries=3, extra=None):
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, slug(url + ("#full" if extra else "")))
    if USE_CACHE:
        return open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    for i in range(tries):
        r = subprocess.run(
            ["npx", "-y", "firecrawl-cli@latest", "scrape", "--max-age", "0", *(extra or []), url, "-o", path],
            capture_output=True, text=True, timeout=240)
        if r.returncode == 0 and os.path.exists(path) and os.path.getsize(path) > 200:
            return open(path, encoding="utf-8").read()
        time.sleep(4 * (i + 1))
    print("  ! niet gelukt:", url, (r.stderr or "")[-200:].strip())
    return ""


# ---------------------------------------------------------------- helpers
def clean(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)        # images
    s = re.sub(r"\s*•\s*", " · ", s).strip(" ·")
    s = s.replace("\\|", "|").replace("\\", "")
    return re.sub(r"[ \t]+", " ", s).strip()


def codes(s):
    s = clean(s or "").strip(" /")
    return [c.strip() for c in re.split(r"\s*/\s*", s) if c.strip()] if s else []


def tobrfv(hr, ir):
    if any(c.lower().startswith("tobrfv") for c in hr):
        return "HR"
    if any(c.lower().startswith("tobrfv") for c in ir):
        return "IR"
    return None


SEG = [
    ("rootstock", ("onderstam", "rootstock")),
    ("cocktail", ("cocktail",)),
    ("snack", ("cherry", "snack", "snoep", "mini pruim", "mini plum", "miniplum",
               "baby plum", "midi plum", "grape", "kers", "berry")),
    ("beef", ("vlees", "beef", "coeur")),
    ("plum", ("pruim", "plum", "roma", "san marzano")),
    ("truss", ("tros", "cluster", "tussentype", "intense", "vine")),
    ("round", ("los", "rond", "round", "standaard")),
]


def segment(*parts):
    t = " ".join(p for p in parts if p).lower()
    for key, words in SEG:
        if any(w in t for w in words):
            return key
    return "other"


def rec(comp, name, url, **kw):
    r = {"id": comp["id"] + ":" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
         "company": comp["id"], "name": name, "url": url}
    r.update({k: v for k, v in kw.items() if v not in (None, "", [])})
    return r


# ---------------------------------------------------------------- parsers
def p_rijkzwaan(comp):
    out, seen, n = [], set(), comp.get("start", 1)
    while n < 20:
        url = comp["list"] + (comp["paged"].format(n=n) if n > 1 else "")
        md = fetch(url)
        items = re.split(r"\n#{5} \[", md)[1:]
        fresh = 0
        for it in items:
            m = re.match(r"([^\]]+)\]\(([^)]+)\)", it)
            if not m or m.group(1) in seen:
                continue
            name, link = m.group(1).strip(), m.group(2)
            seen.add(name); fresh += 1
            meta = re.search(r"\n(Tomaat[^\n]*)", it)
            parts = [p.strip() for p in clean(meta.group(1)).split("|")] if meta else []
            hr = codes((re.search(r"\*\*HR:\*\*([^\n]*)", it) or [None, ""])[1])
            ir = codes((re.search(r"\*\*IR:\*\*([^\n]*)", it) or [None, ""])[1])
            typ = parts[1] if len(parts) > 1 else ""
            harvest = parts[2] if len(parts) > 2 else ""
            labels = parts[3:]
            out.append(rec(comp, name.title().replace(" Rz ", " RZ ").replace("Rz F1", "RZ F1"), link,
                           type=typ, harvest=harvest, segment=segment(typ, harvest),
                           hr=hr, ir=ir, tobrfv=tobrfv(hr, ir), labels=labels))
        if not fresh:
            break
        n += 1
    if comp.get("details"):
        for r in out:
            d = fetch(r["url"])
            kv = dict((k.strip(), clean(v).split("\n")[0]) for k, v in
                      re.findall(r"\*\*([^*\n]+)\*\*\n+([^\n]+)", d))
            r["code"] = kv.get("Introductienummer")
            r["fruit_weight"] = kv.get("Gemiddeld vruchtgewicht")
            r["color"] = kv.get("Vruchtkleur")
            r["cultivation"] = kv.get("Teeltwijze")
            r["tagline"] = kv.get("Beschrijving")
            tr = re.search(r"Belangrijkste eigenschappen\n+((?:- [^\n]+\n?)+)", d)
            if tr:
                r["traits"] = [clean(x[2:]) for x in tr.group(1).strip().split("\n")]
            for k in [k for k, v in r.items() if v in (None, "", [])]:
                del r[k]
    return out


def p_enza(comp):
    md = fetch(comp["list"])
    base = "https://www.enzazaden.com/nl/producten-en-diensten/onze-producten/tomaat/"
    out, last = [], 0
    for m in re.finditer(r"\]\((" + re.escape(base) + r"[^)\s]+)\)", md):
        chunk = md[last:m.start()]
        last = m.end()
        if "Resistenties" not in chunk and "Type:" not in chunk:
            continue
        chunk = chunk[chunk.rfind("\n["):] if "\n[" in chunk else chunk
        hrflag = "HrToBrfv" in chunk
        lines = [clean(l) for l in chunk.split("\n")]
        lines = [l.lstrip("[").strip() for l in lines if l.strip() and clean(l)]
        name = lines[0] if lines else ""
        typ = next((l.split(":", 1)[1].strip() for l in lines if l.startswith("Type:")), "")
        tag = next((l for l in lines[1:] if not l.startswith(("Type:", "Resistenties"))), "")
        body = "\n".join(lines)
        hr = codes((re.search(r"Resistenties HR:\n?([^\n]*)", body) or [None, ""])[1])
        ir = codes((re.search(r"Resistenties IR:\n?([^\n]*)", body) or [None, ""])[1])
        code = None
        if re.match(r"^[A-Z0-9.\-]+\]?$", tag):
            code, tag = tag.rstrip("]"), ""
        if tag in hr or tag in ir or "/" in tag and ":" in tag:
            tag = ""
        out.append(rec(comp, name, m.group(1), type=typ, segment=segment(typ), tagline=tag, code=code,
                       hr=hr, ir=ir, tobrfv=tobrfv(hr, ir) or ("HR" if hrflag else None),
                       new=True if "new-product" in chunk else None))
    if comp.get("details"):
        KEYS = ["Gewas", "Type", "Subtype", "Resistenties HR", "Resistenties IR", "Tolerantie",
                "Artificial Lighting", "Raseigenschappen", "Vorm", "Gewicht", "Kleur", "Plant type",
                "Biologisch", "HR ToBRFV", "Teeltwijze", "Oogst", "Segment"]
        for r in out:
            d = fetch(r["url"])
            if "\nDetails\n" not in d:
                continue
            head = d.split("\nDetails\n")[0]
            desc = re.search(r"\n# [^\n]+\n+([^!\[\n][^\n]{20,})", head)
            block = [l.strip() for l in d.split("\nDetails\n", 1)[1].split("\n") if l.strip()]
            kv, i = {}, 0
            while i < len(block) - 1 and not block[i].startswith(("[", "**", "Ras met")):
                if block[i] in KEYS:
                    kv[block[i]] = clean(block[i + 1]); i += 2
                else:
                    i += 1
            r["tagline"] = r.get("tagline") or (clean(desc.group(1)) if desc else None)
            if desc and r.get("tagline") != clean(desc.group(1)):
                r["description"] = clean(desc.group(1))
            r["fruit_weight"] = kv.get("Gewicht")
            r["color"] = kv.get("Kleur")
            r["plant"] = kv.get("Plant type")
            if kv.get("Subtype"):
                r["type"] = (r.get("type") or "") + " · " + kv["Subtype"]
            cult = [x for x in ("Belicht" if kv.get("Artificial Lighting") == "Ja" else None, kv.get("Teeltwijze")) if x]
            r["cultivation"] = ", ".join(cult) or None
            if kv.get("Tolerantie"):
                r["res"] = codes(kv["Tolerantie"])
            labels = (r.get("labels") or []) + (["Biologisch"] if kv.get("Biologisch") == "Ja" or "vitalis_logo" in head else [])
            r["labels"] = labels or None
            specs = {k: v for k, v in (("Vruchtvorm", kv.get("Vorm")), ("Raseigenschappen", kv.get("Raseigenschappen"))) if v}
            r["specs"] = specs or None
            for k in [k for k, v in r.items() if v in (None, "", [])]:
                del r[k]
    return out


def p_syngenta(comp):
    out, seen, n = [], set(), comp.get("start", 0)
    while n < 20:
        md = fetch(comp["list"] + comp["paged"].format(n=n))
        lines = [l.strip() for l in md.split("\n") if l.strip()]
        fresh, new_flag, prev = 0, False, ""
        for i, l in enumerate(lines):
            if l == "NEW":
                new_flag = True
            elif l.startswith("### ") and prev.startswith("Tomaat"):
                name = l[4:].strip()
                rest = [x for x in lines[i + 1:i + 4] if not x.startswith(("![", "NEW", "Tomaat", "###"))]
                typ = clean(rest[0]) if rest else ""
                tag = clean(rest[1]) if len(rest) > 1 else ""
                if typ and not re.search(r"tomaat|specialiteit", typ, re.I):
                    typ, tag = "", typ          # geen segmentregel: eerste regel is de omschrijving
                tb = None
                if re.search(r"tobrfv", tag, re.I):
                    tb = "IR" if re.search(r"tobrfv\W+ir|\bir\W+tobrfv", tag, re.I) else \
                         "HR" if re.search(r"\bhr\W+tobrfv|tobrfv\W+hr", tag, re.I) else "R"
                if name not in seen:
                    seen.add(name); fresh += 1
                    nm = name if re.search(r"\d", name) else name.title()
                    out.append(rec(comp, nm, comp["list"], type=typ, tagline=tag,
                                   segment=segment(typ, tag), new=new_flag or None,
                                   market=prev.replace("Tomaat", "").strip() or None,
                                   tobrfv=tb))
                new_flag = False
            prev = l
        if not fresh:
            break
        n += 1
    if comp.get("details"):
        for r in out:
            url = comp["detail"].format(slug=re.sub(r"[^a-z0-9]+", "-", r["name"].lower()).strip("-"))
            d = fetch(url)
            if "# " not in d:
                continue
            d = d.split("## Gerelateerde producten")[0]
            r["url"] = url
            head = dict(re.findall(r"\n([A-Z][a-z]+):\n+([^\n]+)", d))
            specs = {k.strip(): clean(v) for k, v in re.findall(r"^\| ([^|#\n]+?) \| ([^|\n]+?) \|$", d, re.M)
                     if k.strip() not in ("---", "")}
            hr = codes((re.search(r"Zeer resistent \| ([^|\n]+)", d) or [None, ""])[1].replace(": ", ":"))
            ir = codes((re.search(r"Gemiddeld resistent \| ([^|\n]+)", d) or [None, ""])[1].replace(": ", ":"))
            grow = re.search(r"#### Voor telers[^\n]*\n+((?:[^#\n][^\n]*\n+)+)", d)
            w = specs.pop("Gemiddeld gewicht in trial", None)
            r.update({"hr": hr, "ir": ir, "tobrfv": tobrfv(hr, ir) or r.get("tobrfv"),
                      "new": True if re.search(r"^# [^\n]+\n+NEW\n", d, re.M) else None,
                      "fruit_weight": (w + " g") if w and re.match(r"^[\d.,\- ]+$", w) else w,
                      "color": specs.pop("Vruchtkleur", None),
                      "cultivation": ", ".join(x for x in (head.get("Ecologie"), specs.pop("Type", None), head.get("Teeltcyclus")) if x),
                      "plant": specs.pop("Groeikracht", None),
                      "traits": [clean(x) for x in grow.group(1).strip().split("\n") if x.strip()] if grow else None,
                      "specs": specs or None})
            for k in [k for k, v in r.items() if v in (None, "", [])]:
                del r[k]
    return out


def p_nunhems(comp):
    md = fetch(comp["list"])
    out, head = [], None
    for l in md.split("\n"):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if cells and cells[0] == "Variety":
            head = cells
            continue
        if not head or len(cells) != len(head) or not re.search(r"F1|\d", cells[0]) or cells[0].startswith("---"):
            continue
        row = dict(zip(head, cells))
        name = clean(row["Variety"]).replace("*", "").strip()
        hr, ir, other = [], [], []
        for col in head[6:]:
            v = row.get(col, "")
            if not v:
                continue
            m = re.match(r"(HR|IR|R)\s*(?:\(([^)]*)\))?", v)
            lvl, race = (m.group(1), m.group(2)) if m else (v, None)
            code = col.replace(" (AE)", ":A-E") if col.startswith("Pf") else col + (":" + race if race else "")
            (hr if lvl == "HR" else ir if lvl == "IR" else other).append(code)
        cult = [c for c in ("umbrella", "lighted") if row.get(c) == "✓"]
        out.append(rec(comp, name, comp["list"], type=row["Segment"].replace("  ", " "),
                       segment=segment(row["Segment"]), fruit_weight=row["Fruit weight"],
                       plant=row["Plant type"], cultivation=", ".join(cult),
                       hr=hr, ir=ir, res=other,
                       tobrfv=tobrfv(hr, ir) or ("R" if "ToBRFV" in other else None),
                       labels=["EU-registratie aangevraagd"] if "\\*" in row["Variety"] or "*" in row["Variety"] else None))
    return out


def p_hazera(comp):
    md = fetch(comp["list"])
    out = []
    for m in re.finditer(r"\[!\[[^\]]*\]\([^)]*\)\\?\n(.*?)\]\((https://nl\.hazera\.com/en/crops/[^)]+)\)", md, re.S):
        body, link = m.group(1), m.group(2)
        name = (re.search(r"\*\*([^*]+)\*\*", body) or [None, ""])[1].strip()
        if not name:
            continue
        flag = "IR" if "tobrfvIR" in body else "HR" if "tobrfvHR" in body else None
        r = rec(comp, name, link, tobrfv=flag, labels=["High-Tech"] if "High-Tech" in body else None)
        if comp.get("details"):
            d = fetch(link)
            g = lambda k: (re.search(r"\n" + k + r"\n+([^\n]+)", d) or [None, None])[1]
            b = lambda k: (re.search(r"\*\*" + k + r":\*\*\s*([^\n]+)", d) or [None, None])[1]
            r["tagline"] = (re.search(r"## " + re.escape(name) + r"\n+(?:!\[[^\n]*\n+)*([^!\n][^\n]+)", d) or [None, None])[1]
            r["type"] = g("Crop Type")
            r["color"] = g("Skin Color")
            r["res"] = codes((g("Resistances") or "").replace(",", "/"))
            # Nieuwere opmaak: "Resistances HR: Vd, ToMV, Fol(1)" (en eventueel "IR: ...") in de tekst
            inl = re.search(r"Resistances\s+((?:HR|IR):[^\n]+)", d)
            if inl and not r["res"]:
                txt = re.sub(r"\b(?:HR|IR):\s*", "", inl.group(1)).replace(";", ",")
                r["res"] = codes(re.sub(r"\((\d[^)]*)\)", r":\1", txt).replace(",", "/"))
            r["fruit_weight"] = b("Average fruit weight")
            r["traits"] = [clean(x) for x in (b("Fruit"), b("Plant"), b("Yield"), b("Shelf life")) if x]
            r["segment"] = segment(r.get("type"), r.get("tagline"))
            for k in [k for k, v in r.items() if v in (None, "", [])]:
                del r[k]
        out.append(r)
    return out


def p_axia(comp):
    """Eigen Axia-rassen: segmentpagina's -> raspagina's (volledige pagina nodig)."""
    links = {}
    for cat in comp["cats"]:
        md = fetch(comp["base"] + cat + "/")
        for name, url in re.findall(r"\n([^\n\[\]]{2,40})\n+\[Bekijk\]\((https://www\.axiaseeds\.com/nl/segments-overview/[^)]+)\)", md):
            links.setdefault(url, {"name": clean(name), "cats": []})["cats"].append(cat)
    out = []
    for url, info in links.items():
        d = fetch(url, extra=["--full-page", "--wait-for", "3000"])
        m = re.search(r"\n# ([^\n]+)\n(.*?)(?:\nAxia Vegetable Seeds\n|$)", d, re.S)
        name = clean(m.group(1)) if m else info["name"]
        body = m.group(2) if m else ""
        kv = {k.strip(): clean(v) for k, v in re.findall(r"- \*\*([^*:]+):\*\*\s*([^\n]+)", body)}
        trs = [clean(x) for x in re.findall(r"- \*\*✓\*\*\s*([^\n]+)", body)]
        hr = codes(re.sub(r"[\[\]*]|\(http[^)]*\)", "", kv.pop("HR", "")).replace(": ", ":"))
        ir = codes(re.sub(r"[\[\]*]|\(http[^)]*\)", "", kv.pop("IR", "")).replace(": ", ":"))
        apps = re.findall(r"\.svg\)([A-Za-zÀ-ÿ ]+)\n", body)
        cats = [c for c in info["cats"] if not c.startswith("xr")]
        seg_txt = " ".join([kv.get("Segment", "")] + cats)
        labels = ["XR"] if (" XR" in " " + name or any(c.startswith("xr") for c in info["cats"])) else []
        specs = {k: v for k, v in (("Vruchtvorm", kv.get("Vruchtvorm")), ("Snoeiadvies", kv.get("Snoeiadvies")),
                                   ("Toepassingen", ", ".join(a.strip() for a in apps) if apps else None)) if v}
        photo, leaflet = None, None
        lm = re.search(r"\[Download leaflet\]\((https://[^)\s]+\.pdf)\)", d)
        if lm:
            leaflet = lm.group(1)
            pm = re.search(r"\n!\[[^\]]*\]\((https://www\.axiaseeds\.com/wp-content/uploads/[^)\s]+\.(?:jpe?g|png|webp))", d[lm.end():], re.I)
            photo = pm.group(1) if pm else None
        r = rec(comp, name, url, photo=photo, leaflet=leaflet, type=kv.get("Segment"), segment=segment(seg_txt.replace("-nl", "").replace("-", " ")),
                harvest=kv.get("Oogst"), color=kv.get("Kleur"), fruit_weight=kv.get("Weight") or kv.get("Gewicht"),
                hr=hr, ir=ir, tobrfv=tobrfv(hr, ir), traits=trs, labels=labels, specs=specs or None)
        out.append(r)
    return out


def p_bayer(comp):
    """Vegetables by Bayer: merken De Ruiter (glastuinbouw) en Seminis (vollegrond)."""
    md = fetch(comp["list"], extra=["--wait-for", "5000"])
    items = {}
    for m in re.finditer(r"(\*\*Nieuw\*\*\s*\n+)?### (DE RUITER|SEMINIS)\s+Tomaat\s+([^\n]+)\n(.*?)\[[^\]]*Bekijk productdetails\]\((https://[^)\s]+)\)", md, re.S):
        new, brand, name, body, url = m.group(1), m.group(2).title(), clean(m.group(3)), m.group(4), m.group(5)
        name = name if re.search(r"\d", name) else name.title()   # codes (DRC 564) in hoofdletters
        mat = re.search(r"Maturity Group:\s*([^\n]+)", body)
        desc = re.search(r"\n- ([^\n]{20,})", body)
        it = items.setdefault(name, {"brands": [], "url": url, "new": False, "maturity": None, "desc": None})
        it["brands"].append(brand)
        it["new"] = it["new"] or bool(new)
        if mat and mat.group(1).strip() not in ("null", ""):
            it["maturity"] = clean(mat.group(1))
        it["desc"] = it["desc"] or (clean(desc.group(1)) if desc else None)
    out = []
    for name, it in items.items():
        d = fetch(it["url"], extra=["--wait-for", "4000"])
        body = d.split("_Hoge resistentie (HR)_")[0]
        prof = re.search(r"\nProfiel\n+([^\n]+)\n+([^\n-][^\n]+)", body)
        sect = lambda h: [clean(x) for x in re.findall(r"^- ([^\n]+)", (re.search(r"#### " + h + r"\n+((?:- [^\n]+\n?)+)", body) or [None, ""])[1], re.M)]
        hr = codes((re.search(r"HOGE RESISTENTIE \(HR\)\n+([^\n]+)", body) or [None, ""])[1])
        ir = codes((re.search(r"INTERMEDIA?I?RE RESISTENTIE \(IR\)\n+([^\n]+)", body) or [None, ""])[1])
        kv = {k.strip().capitalize(): clean(v) for k, v in re.findall(r"\n([A-Z][A-Z ]{2,30})\n+\*\*([^*\n]+)\*\*", body)}
        tag = clean(prof.group(2)) if prof else it["desc"]
        traits = sect("Kenmerken")
        w = kv.pop("Gemiddeld vruchtgewicht", None)
        seg_hint = " ".join(x for x in [tag or "", " ".join(traits), it["desc"] or ""])
        seg = segment(seg_hint)
        if seg in ("other", "round", "truss") and w:
            mid = [float(x) for x in re.findall(r"\d+", w)]
            mid = sum(mid) / len(mid) if mid else None
            if mid and seg == "other":
                seg = "snack" if mid < 30 else "cocktail" if mid < 70 else "truss" if "tros" in seg_hint.lower() else "beef" if mid >= 180 else "round"
        ren = {"Vorm": "Vruchtvorm", "Segment": "Maatklasse"}      # Bayer-segment = maatklasse (S/M/L)
        specs = {ren.get(k, k): v for k, v in kv.items() if k not in ("Vrucht kleur",)}
        if it["maturity"]:
            specs["Rijpheidsgroep"] = it["maturity"]
        benefits = sect("Voordelen")
        if benefits:
            specs["Voordelen"] = "; ".join(benefits)
        r = rec(comp, name, it["url"], segment=seg, tagline=tag,
                fruit_weight=w, color=kv.get("Vrucht kleur"), cultivation=clean(prof.group(1)) if prof else None,
                hr=hr, ir=ir, tobrfv=tobrfv(hr, ir), traits=traits, labels=it["brands"],
                new=True if it["new"] else None, specs=specs or None)
        out.append(r)
    return out


PARSERS = {"rijkzwaan": p_rijkzwaan, "enza": p_enza, "syngenta": p_syngenta,
           "nunhems": p_nunhems, "hazera": p_hazera, "axia": p_axia, "bayer": p_bayer}


# ---------------------------------------------------------------- diff
# Velden waarvan het wegvallen zelf betekenis heeft (label "nieuw" eraf is echt nieuws).
# Bij alle andere velden betekent "niet meer gevonden" meestal: site anders opgemaakt of
# niet goed geladen. Dan houden we de vorige waarde vast en markeren we hem (zie carry()).
ABSENCE_MEANS_CHANGE = {"new", "labels"}
# Velden die we bij een mogelijke hernoeming vergelijken (afgeleid/label telt niet mee)
RENAME_KEYS = ["tagline", "type", "hr", "ir", "res", "fruit_weight", "color", "plant", "specs", "segment"]


def norm(v):
    """Vergelijkbare vorm: volgorde in lijsten en in 'A, B'-teksten telt niet mee."""
    if isinstance(v, list):
        return tuple(sorted(norm(x) if isinstance(x, (list, dict)) else str(x).strip() for x in v))
    if isinstance(v, dict):
        return tuple(sorted((k, norm(x)) for k, x in v.items()))
    if isinstance(v, str) and ", " in v:
        return tuple(sorted(p.strip() for p in v.split(",")))
    return v


def same(a, b, field=None):
    if norm(a) == norm(b):
        return True
    if field in ("hr", "ir", "res") and isinstance(a, list) and isinstance(b, list):
        base = lambda c: re.split(r"[:(]", c, maxsplit=1)[0].strip()
        if sorted(map(base, a)) != sorted(map(base, b)):
            return False
        # zelfde ziektes; alleen meer of minder detail (Fol <-> Fol:1) door andere opmaak op de site
        da, db = set(a) - set(b), set(b) - set(a)
        return all(c == base(c) for c in da) or all(c == base(c) for c in db)
    return False


def carry(prev_vs, cur_vs, prev_date):
    """Veld dat vorige keer wél en nu niet gevonden is: vorige waarde houden + markeren.
    Zo wordt een leesfout of verbouwde site geen 'wijziging' in TomAIto."""
    p = {r["id"]: r for r in prev_vs}
    held = []
    for r in cur_vs:
        o = p.get(r["id"])
        if not o:
            continue
        unseen = dict(o.get("unseen") or {})
        for f in TRACK:
            if f in ABSENCE_MEANS_CHANGE or f == "segment":
                continue
            if r.get(f) in (None, "", [], {}) and o.get(f) not in (None, "", [], {}):
                r[f] = o[f]
                unseen.setdefault(f, prev_date)   # laatst echt gezien (blijft staan zolang het ontbreekt)
                held.append((r["company"], r["name"], f))
            else:
                unseen.pop(f, None)
        if unseen:
            r["unseen"] = unseen
        else:
            r.pop("unseen", None)
    return held


def diff(old, new):
    o = {r["id"]: r for r in old}
    n = {r["id"]: r for r in new}
    ev = []
    added, removed = n.keys() - o.keys(), o.keys() - n.keys()
    # Hernoeming (bv. proefcode -> handelsnaam): verdwenen + nieuw bij hetzelfde bedrijf met dezelfde gegevens
    for k in sorted(added):
        hit = [r for r in removed if o[r]["company"] == n[k]["company"]
               and any(o[r].get(f) for f in RENAME_KEYS)
               and all(same(o[r].get(f), n[k].get(f)) for f in RENAME_KEYS)]
        if len(hit) == 1:
            r = hit[0]
            removed.discard(r)
            ev.append({"kind": "renamed", "id": k, "company": n[k]["company"], "name": n[k]["name"],
                       "from_name": o[r]["name"], "from_id": r})
    renamed = {e["id"] for e in ev}
    for k in added - renamed:
        # site_new: het bedrijf zelf noemt het ras nieuw. Zonder dat label is het alleen "voor het eerst gezien"
        # (bv. omdat de lijst op de site nu meer rassen toont), niet per se nieuw in het aanbod.
        ev.append({"kind": "added", "id": k, "company": n[k]["company"], "name": n[k]["name"],
                   "site_new": bool(n[k].get("new"))})
    for k in removed:
        ev.append({"kind": "removed", "id": k, "company": o[k]["company"], "name": o[k]["name"]})
    # Bedrijf waarvan we het label "nieuw" vorige keer nog niet lazen: dat label nu niet als wijziging tellen
    new_known = {r["company"] for r in old if r.get("new")}
    for k in n.keys() & o.keys():
        ch = [{"field": f, "from": o[k].get(f), "to": n[k].get(f)} for f in TRACK
              if f != "specs" and not same(o[k].get(f), n[k].get(f), f)
              and not (f == "new" and n[k]["company"] not in new_known)]
        so, sn = o[k].get("specs") or {}, n[k].get("specs") or {}
        ch += [{"field": s, "from": so.get(s), "to": sn.get(s)} for s in sorted(set(so) | set(sn))
               if not same(so.get(s), sn.get(s))]
        if ch:
            ev.append({"kind": "changed", "id": k, "company": n[k]["company"],
                       "name": n[k]["name"], "fields": ch})
    return sorted(ev, key=lambda e: (e["company"], e["kind"], e["name"]))


def coverage(vs):
    """Per bedrijf: hoeveel rassen een veld hebben dat echt op de site gelezen is."""
    out = {}
    for r in vs:
        c = out.setdefault(r["company"], {"n": 0})
        c["n"] += 1
        for f in ("tagline", "type", "res_any", "fruit_weight"):
            val = (r.get("hr") or r.get("ir") or r.get("res")) if f == "res_any" else r.get(f)
            seen = val and not ({"hr", "ir", "res"} & set(r.get("unseen") or {}) if f == "res_any"
                                else f in (r.get("unseen") or {}))
            c[f] = c.get(f, 0) + (1 if seen else 0)
    return out


def check_report(prev, snap, events, held):
    """Controlerapport: wat moet een mens (of de geplande run) nalopen voor publicatie."""
    rep = {"date": snap["date"], "since": prev["date"] if prev else None, "blocking": [], "review": [], "ok": []}
    pc = {s["id"]: s["count"] for s in (prev or {}).get("status", [])}
    for s in snap["status"]:
        before = pc.get(s["id"])
        if not s["ok"]:
            rep["review"].append(f"{s['id']}: bron niet gelezen, vorige meting ({s.get('stale')}) aangehouden")
        elif before and s["count"] < 0.7 * before:
            rep["blocking"].append(f"{s['id']}: {s['count']} rassen, was {before} (meer dan 30% minder)")
    if prev:
        cp, cn = coverage(prev["varieties"]), coverage(snap["varieties"])
        for co, c in cn.items():
            for f in ("tagline", "type", "res_any", "fruit_weight"):
                a, b = cp.get(co, {}).get(f, 0), c.get(f, 0)
                if a >= 3 and b < 0.7 * a:
                    rep["review"].append(f"{co}: veld '{f}' nog bij {b} van {c['n']} rassen gelezen (was {a}): opmaak site veranderd?")
    for co, name, f in held:
        rep["review"].append(f"{co} · {name}: '{f}' niet meer op de site gevonden; vorige waarde aangehouden")
    for e in events:
        if e["kind"] == "renamed":
            rep["review"].append(f"{e['company']} · {e['from_name']} -> {e['name']}: hernoemd (zelfde gegevens), controleer")
        elif e["kind"] == "added" and not e.get("site_new"):
            rep["review"].append(f"{e['company']} · {e['name']}: voor het eerst gezien, maar niet als nieuw gemarkeerd op de site")
        elif e["kind"] == "removed":
            rep["review"].append(f"{e['company']} · {e['name']}: uit aanbod, controleer of de pagina echt weg is")
        elif e["kind"] == "changed" and any(f["field"] in ("hr", "ir", "res", "tobrfv") for f in e["fields"]):
            rep["review"].append(f"{e['company']} · {e['name']}: resistenties gewijzigd, controleer op de site")
        else:
            rep["ok"].append(f"{e['company']} · {e['name']}: {e['kind']}")
    return rep


# ---------------------------------------------------------------- main
def main():
    src = json.load(open(os.path.join(ROOT, "mi", "sources.json"), encoding="utf-8"))
    os.makedirs(SNAP, exist_ok=True)
    allv, status = [], []
    for c in src["competitors"]:
        fn = PARSERS.get(c.get("parser"))
        if not fn:
            status.append({"id": c["id"], "count": 0, "ok": False, "note": c.get("note")})
            continue
        global USE_CACHE
        USE_CACHE = "--cache" in sys.argv or bool(ONLY and c["id"] not in ONLY)
        print("·", c["name"], "(cache)" if USE_CACHE else "")
        try:
            vs = fn(c)
        except Exception as e:  # één bron mag de rest niet stoppen
            print("  ! fout:", e)
            vs = []
        print("  ", len(vs), "rassen")
        status.append({"id": c["id"], "count": len(vs), "ok": bool(vs), "source": c["list"]})
        allv += vs

    prev_files = sorted(f for f in os.listdir(SNAP) if f.endswith(".json") and f[:10] != TODAY)
    snap = {"date": TODAY, "status": status, "varieties": sorted(allv, key=lambda r: (r["company"], r["name"]))}

    # Bron die nu faalt: vorige meting van dat bedrijf houden (anders lijkt alles 'verdwenen')
    prev, held = None, []
    if prev_files:
        prev = json.load(open(os.path.join(SNAP, prev_files[-1]), encoding="utf-8"))
        for s in status:
            if not s["ok"] and any(v["company"] == s["id"] for v in prev["varieties"]):
                snap["varieties"] += [v for v in prev["varieties"] if v["company"] == s["id"]]
                s["stale"] = prev["date"]
        # Velden die nu niet gevonden zijn: vorige waarde houden (geen schijnwijziging)
        held = carry(prev["varieties"], [v for v in snap["varieties"]
                                         if not any(s["id"] == v["company"] and s.get("stale") for s in status)],
                     prev["date"])
        snap["varieties"].sort(key=lambda r: (r["company"], r["name"]))

    json.dump(snap, open(os.path.join(SNAP, TODAY + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    # Wijzigingslog opnieuw opbouwen uit alle metingen
    files = sorted(f for f in os.listdir(SNAP) if f.endswith(".json"))
    log, last = [], None
    for f in files:
        cur = json.load(open(os.path.join(SNAP, f), encoding="utf-8"))
        if last:
            ev = diff(last["varieties"], cur["varieties"])
            log.append({"date": cur["date"], "since": last["date"], "events": ev})
        last = cur
    json.dump({"dates": [f[:10] for f in files], "log": log},
              open(os.path.join(DATA, "changes.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    n = len(log[-1]["events"]) if log else 0
    print(f"\nMeting {TODAY}: {len(snap['varieties'])} rassen · {n} wijzigingen t.o.v. vorige meting")

    rep = check_report(prev, snap, log[-1]["events"] if log else [], held)
    json.dump(rep, open(os.path.join(DATA, "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nCONTROLE (data/mi/tomato/check.json)")
    for k, lab in (("blocking", "NIET PUBLICEREN"), ("review", "Nalopen op de site"), ("ok", "Zonder bijzonderheden")):
        for x in rep[k]:
            print(f"  [{lab}] {x}")
    if not (rep["blocking"] or rep["review"] or rep["ok"]):
        print("  geen bijzonderheden")


if __name__ == "__main__":
    main()
