#!/usr/bin/env python3
"""Hey Sem.AI · vertalingen voor Market Intelligence.

Verzamelt alle teksten uit de rassendata en nieuwskoppen die vertaald moeten worden
en houdt een vertaalbestand bij: data/mi/i18n.json  ->  {"tekst": {"nl": "...", "en": "..."}}.

  python3 mi/i18n.py --todo     # schrijft data/mi/i18n_todo.json met nog niet vertaalde teksten
  python3 mi/i18n.py --merge F  # voegt vertalingen uit bestand F toe aan i18n.json

Teksten die nog niet in het bestand staan, vertaalt Hey Sem.AI zelf met Claude (en bewaart die
in de browser). Zo is de weergave altijd in de gekozen taal.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DICT = os.path.join(ROOT, "data", "mi", "i18n.json")
TODO = os.path.join(ROOT, "data", "mi", "i18n_todo.json")
SNAP = os.path.join(ROOT, "data", "mi", "tomato", "snapshots")
NEWS = os.path.join(ROOT, "data", "mi", "news", "articles.json")

FIELDS = ("type", "tagline", "description", "color", "cultivation", "plant", "harvest")
KEEP = re.compile(r"^[\d\s.,\-–/%°()+]*$", re.I)   # getallen e.d. niet vertalen


def strings():
    snaps = sorted(f for f in os.listdir(SNAP) if f.endswith(".json"))
    out = []
    if snaps:
        s = json.load(open(os.path.join(SNAP, snaps[-1]), encoding="utf-8"))
        for v in s["varieties"]:
            out += [v.get(k) for k in FIELDS]
            out += v.get("traits") or []
            for k, x in (v.get("specs") or {}).items():
                out += [k, x]
    if os.path.exists(NEWS):
        for a in json.load(open(NEWS, encoding="utf-8"))["articles"]:
            out += [a.get("title"), a.get("excerpt")]
    seen, res = set(), []
    for x in out:
        if x and isinstance(x, str) and x not in seen and not KEEP.match(x.strip()):
            seen.add(x)
            res.append(x)
    return res


def load():
    return json.load(open(DICT, encoding="utf-8")) if os.path.exists(DICT) else {}


def main():
    d = load()
    if "--merge" in sys.argv:
        new = json.load(open(sys.argv[sys.argv.index("--merge") + 1], encoding="utf-8"))
        for k, v in new.items():
            if isinstance(v, dict) and v.get("nl") and v.get("en"):
                d[k] = {"nl": v["nl"], "en": v["en"]}
        json.dump(dict(sorted(d.items())), open(DICT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print(len(d), "vertalingen")
    todo = [x for x in strings() if x not in d]
    if "--todo" in sys.argv:
        json.dump(todo, open(TODO, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(todo), "nog te vertalen")


if __name__ == "__main__":
    main()
