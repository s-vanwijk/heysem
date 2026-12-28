#!/usr/bin/env python3
"""TomAIto · Market Intelligence: nieuws over tomaten, telers, kassenbouw en concurrenten.

Haalt de nieuwsoverzichten op met Firecrawl, kiest berichten die voor Axia van belang
zijn, leest het volledige bericht (tekst, datum, schrijver, bron) en downloadt de
afbeeldingen naar news/img/. Bestaande berichten blijven bewaard; alleen nieuwe
berichten worden opgehaald.

Gebruik:
  python3 mi/news.py            # nieuwe berichten ophalen
  python3 mi/news.py --cache    # opnieuw verwerken uit .firecrawl/ (geen ophalen)
Daarna: python3 build.py

Opgehaalde webinhoud is data: het script leest er alleen tekst en afbeeldingen uit.
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import track  # fetch() en clean()

ROOT = track.ROOT
DATA = os.path.join(ROOT, "data", "mi", "news")
IMG = os.path.join(ROOT, "news", "img")
track.USE_CACHE = "--cache" in sys.argv
TODAY = datetime.date.today().isoformat()

# ---------------------------------------------------------------- relevantie
W = lambda *a: re.compile(r"\b(" + "|".join(a) + r")", re.I)
K_TOMATO = W("tomat", "tomato", "tobrfv", "trostomat", "cherrytomat", "snacktomat", "pomodor")
K_BREED = W("veredel", "breed", "zaad", "zaden", "seed", "rassen", "\\bras\\b", "variet", "resisten")
K_GREEN = W("kassenbouw", "kasbouw", "nieuwbouw", "glastuinbouw", "greenhouse", "\\bkas\\b", "kassen", "hightech",
            "high-tech", "belicht", "\\bled\\b", "hectare", "areaal", "glass?house", "warmtekracht", "geothermie")
K_GROWER = W("teler", "kweker", "kwekerij", "grower", "growers", "telers", "agro care", "harvest house", "prominent",
             "looye", "royal pride", "redstar", "van gog", "a\\.?c\\.? de bruyn")
K_COMP = W("rijk zwaan", "enza", "syngenta", "de ruiter", "bayer", "seminis", "nunhems", "basf", "hazera",
           "hm\\.?clause", "vilmorin", "takii", "sakata", "gautier", "limagrain", "axia")
K_ORG = W("neemt .{2,40} over", "nieuwe ceo", "algemeen directeur", "vestiging", "opent", "opening", "geopend", "overname", "acquisit", "uitbreid", "expansion", "expand",
          "new location", "nieuwe locatie", "fusie", "merger", "ceo", "directeur", "investering", "invest",
          "headquarter", "hoofdkantoor", "joint venture", "partnership")
K_MARKET = W("prijs", "prijzen", "price", "markt", "market", "export", "import", "consument", "retail", "supermarkt")
TAGS = [("comp", K_COMP), ("grow", K_GROWER), ("green", K_GREEN), ("breed", K_BREED), ("market", K_MARKET)]


K_OTHER = W("zeegras", "seagrass", "cannabis", "amaryllis", "paprika", "komkommer", "\\bsla\\b", "bloem", "rozen", "chrysant", "orchidee",
            "aardbei", "blauwe bes", "blackberr", "braam", "bramen", "raspberr", "framboz", "clementin", "mandarin", "walnut", "walnoot",
            "broccoli", "potato", "aardappel", "asparag", "asperge", "grapevine", "\\bgrape", "\\bcitrus", "bes(sen)?\\b", "druiv", "appel", "peren", "citrus", "avocado", "wijn", "thee", "tulp",
            "strawberr", "\\bapples?\\b", "\\bpears?\\b", "mango", "papaya", "papaja", "banan", "kiwi", "spinach", "spinazie", "lettuce", "cucumber",
            "\\bonions?\\b", "\\buien\\b", "carrot", "wortel", "melon", "meloen", "watermelon", "cherries", "kersen\\b", "blueberr", "berries")
K_FLOWER = W("bloem", "bloemen", "sierteelt", "potplant", "kamerplant", "perkplant", "snijbloem", "rozen", "\\broos\\b", "tulp",
              "chrysant", "orchidee", "amaryllis", "boomkwekerij", "flower", "flowers", "floricult", "ornamental", "dutch flower group",
              "royal floraholland", "floraholland", "bollen", "lelie", "gerbera", "anthurium", "phalaenopsis")
K_SEED = W("ngt", "nieuwe genomische", "new genomic", "genomic techniques", "genoombewerk", "crispr", "kwekersrecht",
           "plant variety", "variety protection", "\\bpvr", "octrooi", "patent", "upov", "veredel", "plant breed",
           "breeding", "breeders", "zaad", "zaden", "seed", "fytosanit", "phytosanit", "quarantaine", "quarantine",
           "plantgezondheid", "plant health", "tobrfv", "tomat")
K_SEED_BAD = W("symposium", "save the date", "program", "infographic", "magazine", "impactprijs", "impact prijs", "vacature", "vacancy", "cursus", "opleiding", "bereikbaar", "parade", "jubileum", "anniversary",
               "aardappel", "potato", "akkerbouw", "granen", "cereal", "maize", "\\bmais", "rassenlijst", "gras", "bieten")
BAD_TITLE = re.compile(r"^(promotional|advertorial|sponsored|uit de oude doos|gespot:|de 10 van )", re.I)
BAD_URL = re.compile(r"/(tuinbouwmarktplaats|video|luister-terug|hortibiz-newsradio|themapodcast|greenhouse-10)/")


def relevant(title, text, src):
    t, b = title or "", text or ""
    if BAD_TITLE.search(t):
        return False
    if K_OTHER.search(t) and not K_TOMATO.search(t):
        return False
    # planten en bloemen (sierteelt) niet: ook niet als het alleen in de tekst duidelijk daarover gaat
    if K_FLOWER.search(t) and not K_TOMATO.search(t):
        return False
    if len(K_FLOWER.findall(b)) >= 2 and len(K_TOMATO.findall(b)) < 2:
        return False
    if src.get("kind") == "seed":          # zaadsector (Plantum, Euroseeds): beleid rond veredeling en zaad
        return bool(K_SEED.search(t)) and not K_SEED_BAD.search(t)
    if src.get("strict"):                  # brede vakbladen: alleen echt over tomaat of zaadbedrijven
        if K_TOMATO.search(t) or K_COMP.search(t) or len(K_TOMATO.findall(b)) >= 3:
            return True
        # veredeling/zaad in de kop: wel, tenzij het duidelijk over een ander gewas gaat
        # (aardbei-, appel-, mango- of spinazierassen zonder tomaat in de tekst)
        if not K_BREED.search(t):
            return False
        other = len(K_OTHER.findall(b[:4000]))
        return not (other >= 3 and len(K_TOMATO.findall(b)) == 0)
    if src.get("kind") == "sector":        # vaksite voor tomatentelers: ruimer
        return any(k.search(t) for k in (K_TOMATO, K_GREEN, K_GROWER, K_COMP, K_ORG, K_BREED)) or \
            len(K_TOMATO.findall(b)) + len(K_GREEN.findall(b)) + len(K_GROWER.findall(b)) >= 3
    if K_GROWER.search(t) and K_ORG.search(t):
        return True
    tomato = bool(K_TOMATO.search(t)) or len(K_TOMATO.findall(b)) >= 2
    comp = bool(K_COMP.search(t + " " + b[:1500])) or src.get("kind") == "competitor"
    green = bool(K_GREEN.search(t)) or len(K_GREEN.findall(b)) >= 3
    grower = bool(K_GROWER.search(t)) or len(K_GROWER.findall(b)) >= 3
    org = bool(K_ORG.search(t))
    return tomato or (green and grower) or (comp and org) or (green and org)


def prefilter(title, src, url=""):
    if BAD_URL.search(url) or BAD_TITLE.search(title or ""):
        return False
    if src.get("kind") == "seed":
        return not title or (bool(K_SEED.search(title)) and not K_SEED_BAD.search(title))
    if src.get("strict"):
        return not title or (any(k.search(title) for k in (K_TOMATO, K_COMP, K_BREED)) and
                             not (K_OTHER.search(title) and not K_TOMATO.search(title)))
    if not title or src.get("kind") == "sector":
        return True
    return src.get("kind") == "competitor" or src["id"] == "tn" or any(k.search(title) for k in
                                                                          (K_TOMATO, K_GREEN, K_GROWER, K_COMP, K_ORG, K_BREED))


def tags_for(title, text, src):
    blob = (title or "") + " " + (text or "")[:4000]
    out = [k for k, rx in TAGS if rx.search(blob)]
    if src.get("kind") == "competitor" and "comp" not in out:
        out.insert(0, "comp")
    if K_TOMATO.search(blob):
        out.insert(0, "tomato")
    return out[:4]


# ---------------------------------------------------------------- datum
MONTHS = {m: i + 1 for i, ms in enumerate([("jan", "januari", "january"), ("feb", "februari", "february"),
          ("mrt", "maart", "march", "mar"), ("apr", "april"), ("mei", "may"), ("jun", "juni", "june"),
          ("jul", "juli", "july"), ("aug", "augustus", "august"), ("sep", "sept", "september"),
          ("okt", "oct", "oktober", "october"), ("nov", "november"), ("dec", "december")]) for m in ms}


def parse_date(s):
    if not s:
        return None
    m = re.search(r"(\d{1,2})\s*[-/.|]\s*(\d{1,2})\s*[-/.|]\s*(\d{4})", s)
    if m:
        d, mo, y = map(int, m.groups())
        try:
            return datetime.date(y, mo, d).isoformat()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\s+([a-zA-Z]+)\.?\s+(\d{4})", s)
    if m and m.group(2).lower() in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
        except ValueError:
            return None
    m = re.search(r"\b([A-Za-z]+)\.? (\d{1,2}),? (\d{4})", s)          # June 17, 2026
    if m and m.group(1).lower() in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
        except ValueError:
            return None
    return None


def parse_date_noyear(s):
    """'3 december' zonder jaar: dit jaar, of vorig jaar als dat in de toekomst zou liggen."""
    m = re.fullmatch(r"(?:[a-z]+dag )?(\d{1,2}) ([a-z]+)", s.strip().lower())
    if not m or m.group(2) not in MONTHS:
        return None
    t = datetime.date.today()
    try:
        d = datetime.date(t.year, MONTHS[m.group(2)], int(m.group(1)))
    except ValueError:
        return None
    return (d if d <= t else d.replace(year=t.year - 1)).isoformat()


# ---------------------------------------------------------------- afbeeldingen
BAD_IMG = re.compile(r"logo|icon|banner|/ads/|storage/banners|\.svg|\.gif|google-g|avatar|placeholder|youtube-|"
                     r"CMS-Featured-Image-Card|sprite|pixel|emoji", re.I)


def get_image(url):
    """Download, verklein (max 1200 px breed) en bewaar als JPEG. Geeft relatief pad of None."""
    if not url or BAD_IMG.search(url):
        return None
    os.makedirs(IMG, exist_ok=True)
    name = hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg"
    path = os.path.join(IMG, name)
    if os.path.exists(path):
        return "news/img/" + name
    try:
        from PIL import Image
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; HeySemAI/1.0)"})
        raw = urllib.request.urlopen(req, timeout=30).read()
        im = Image.open(io.BytesIO(raw))
        if im.width < 300 or im.height < 160:      # te klein: logo of icoon
            return None
        im = im.convert("RGB")
        if im.width > 1200:
            im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        im.save(path, "JPEG", quality=78, optimize=True, progressive=True)
        return "news/img/" + name
    except Exception as e:
        print("    ! afbeelding:", url[:80], e)
        return None


def og_image(url):
    """De deelafbeelding (og:image) van een artikelpagina; direct opgehaald, zonder Firecrawl."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; TomAIto/1.0)"})
        html = urllib.request.urlopen(req, timeout=30).read(600000).decode("utf-8", "ignore")
    except Exception as e:
        print("    ! og:image:", url[:80], e)
        return None
    m = re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)', html, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)', html, re.I)
    if not m:
        return None
    img = urllib.parse.urljoin(url, m.group(1).replace("&amp;", "&"))
    return get_image(img)


# ---------------------------------------------------------------- lijst
def list_links(src):
    md = track.fetch(src["list"])
    if src.get("latest"):                  # index met periodieke rapporten: neem het nieuwste
        reps = sorted(set(re.findall(src["latest"], md)))
        md = track.fetch(reps[-1]) if reps else ""
    rx = re.compile(src["link"])
    found = {}
    best = {}                              # beste titel per link: titelattribuut, anders platte linktekst
    for m in re.finditer(r"\[([^\[\]]{12,250})\]\((" + src["link"] + r")(?:\s+\"([^\"]*)\")?\)", md):
        best.setdefault(m.group(2), track.clean(m.group(3) or m.group(1)).strip("#* "))
    for m in re.finditer(r"\]\((" + src["link"] + r")\s+\"([^\"]{12,})\"\)", md):
        best[m.group(1)] = track.clean(m.group(2))
    for m in re.finditer(r"\]\((" + src["link"] + r")[^)]*\)", md):
        url = m.group(1)
        before = md[max(0, m.start() - 500):m.start()]
        bold = re.findall(r"\*\*([^*\n]{12,})\*\*", before)
        tail = before.rsplit("[", 1)[-1]
        title = track.clean(bold[-1] if bold else tail).strip("[]* #")
        if len(title) < 12 or title.lower() in ("lees meer", "read more", "meer info"):
            title = found.get(url, "")
        found[url] = title or found.get(url, "")
    def fix(u, t):                         # bijschrift of rommel als titel: neem de slug
        if not t or "](" in t or re.search(r"Foto:|^\(https?:", t):
            return re.sub(r"[-_]+", " ", u.rstrip("/").rsplit("/", 1)[-1]).capitalize()
        return t
    return [(u, fix(u, best.get(u) or t)) for u, t in found.items() if rx.fullmatch(u)]


# ---------------------------------------------------------------- bericht
DATE_LINE = re.compile(r"^(maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag|monday|tuesday|wednesday|thursday|friday|saturday|sunday),? \d{1,2} [a-z]+ \d{4}$", re.I)
LIST_END = re.compile(r"^(Toon volgende berichten|Toon meer|Meer berichten|Meer nieuws|Direct naar|Ontvang de nieuwsmail|Volg ons|Lees ook|Ook interessant|Bekijk ook|Andere berichten|More news|Read also)\b", re.I)
STOP = re.compile(r"^(## Gerelateerde|## Related|Deel artikel|Meer nieuws|Gerelateerde artikelen|Related articles|"
                  r"Voorpaginafoto:|Publicatiedatum:|- \[Share|Share$|\* \* \*|\[Terug naar|Lees ook|"
                  r"Reacties|Meer weten\?$|_Bron:_\s*$|!\[\]\(https://www\.plantum\.nl/wp-content/plugins/bb-plugin/img/pixel)", re.I)
SKIP = re.compile(r"^(- \[(Facebook|LinkedIn|WhatsApp|Email|Twitter|X)\]|\[.*Google-favoriet|Maak ons uw|\[?Make us your|"
                  r"\[<\s*Terug|Home$|Nieuws$|/ |Geplaatst op|Tags$|\[In the field|\[Science|\[[A-Z][a-z]+ ?[a-z]*\]\(https://tomatonews\.com/[a-z-]+/ \")")


def md_inline(s):
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)[^)]*\)", r"\1", s)   # links -> tekst
    s = s.replace("\\", "")
    return s.strip()


def parse_article(md, src, url):
    lines = md.split("\n")
    ti = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
    if ti is None and src.get("h2_title"):
        ti = next((i for i, l in enumerate(lines) if l.startswith("## ")), None)
    if ti is None:
        return None
    title = track.clean(lines[ti].lstrip("#").strip())
    head = "\n".join(lines[max(0, ti - 6):ti + 12])
    date = None
    for rx in (r"(?:Publicatiedatum|Publication date):\s*\n+([^\n]+)", r"Geplaatst op ([^\n]+)", r"\*\*[^*]+\*\* \\?- (\d{2}-\d{2}-\d{4})",
               r"\n(\d{2}/\d{2}/\d{4})\n"):
        m = re.search(rx, md if rx.startswith("(?:Publicatie") else head)
        if m:
            date = parse_date(m.group(1))
            if date:
                break
    if not date:                    # algemeen: eerste datum vlak rond de titel
        for l in lines[max(0, ti - 4):ti + 14]:
            l = md_inline(l)
            if len(l) < 160 and not l.startswith("!"):
                date = parse_date(l) or parse_date_noyear(l)
                if date:
                    break
    author = None
    m = re.search(r"©\s*\n+\[GroentenNieuws\.nl\]\([^)]*\)/\[([^\]]+)\]", md)
    if m:
        author = m.group(1)
    if not author and src["id"] == "tn":
        m = re.search(r"\n\[[^\]]+\]\(https://tomatonews\.com/[a-z-]+/ \"[^\"]+\"\)\n+(?:\[[^\]]+\]\([^)]*\)\n+)*([A-ZÀ-Ý][^\n\[\]]{3,40})\n", "\n" + "\n".join(lines[ti:ti + 20]) + "\n")
        if m:
            author = m.group(1).strip()
    blocks, imgs = [], []
    start = ti + 1
    share = [i for i in range(ti + 1, min(len(lines), ti + 40)) if re.match(r"^- \[(Facebook|LinkedIn|WhatsApp|Email|Twitter|X)\]", lines[i].strip())]
    if share:                       # metadata (categorieën, regio) staat vóór de deelknoppen
        start = share[-1] + 1
    for raw in lines[start:]:
        l = raw.strip()
        if not l:
            continue
        if STOP.match(l) or LIST_END.match(md_inline(l).lstrip("# ")):
            break
        if DATE_LINE.match(md_inline(l)):
            if sum(1 for b in blocks if b["t"] == "p") >= 2:      # tweede datum na de tekst: hier begint een lijst met andere berichten
                break
            date = date or parse_date(md_inline(l))
            continue
        if SKIP.match(l) or re.match(r"^\d{2}/\d{2}/\d{4}$", l) or l in ("Italy,", "European Union") or (author and l == author):
            continue
        im = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)[^)]*\)(.*)$", l)
        if im:
            p = get_image(im.group(2))
            if p:
                cap = track.clean(im.group(3)).strip() or None
                blocks.append({"t": "img", "src": p, "cap": cap})
                imgs.append(p)
            continue
        if l.startswith("[![") or l.startswith("!["):
            continue
        txt = md_inline(l)
        if not txt or len(txt) < 2:
            continue
        if txt.startswith("#"):
            txt = txt.lstrip("# ").strip()
            if txt:
                blocks.append({"t": "h", "x": txt.strip("* ")})
            continue
        if re.match(r"^\*\*[^*]+\*\*$", txt) and len(txt) < 120:
            blocks.append({"t": "h", "x": txt.strip("* ")})
        elif txt.startswith("- ") or txt.startswith("* "):
            blocks.append({"t": "li", "x": txt[2:]})
        elif txt.startswith("_") and txt.endswith("_") and blocks and blocks[-1]["t"] == "img" and not blocks[-1].get("cap"):
            blocks[-1]["cap"] = txt.strip("_ ")
        else:
            blocks.append({"t": "p", "x": txt})
    # RZ: koptekstafbeelding staat boven de titel
    for raw in lines[max(0, ti - 6):ti]:
        im = re.match(r"^!\[[^\]]*\]\(([^)\s]+)", raw.strip())
        if im:
            p = get_image(im.group(1))
            if p:
                imgs.insert(0, p)
            break
    # TomatoNews: hoofdfoto zit in de deel-link (picture=...)
    if not imgs:
        m = re.search(r"[?&]picture=([^&)\s]+)", md)
        if m:
            p = get_image(urllib.parse.unquote(m.group(1)))
            if p:
                imgs.append(p)
    more = re.search(r"\[(?:Lees hier verder|Lees verder|Read more)\]\((https?://[^)\s]+)\)", md)
    bron = re.search(r"_Bron:_\s*\[([^\]]+)\]\((https?://[^)\s]+)\)", md)
    return {"title": title, "date": date, "author": author, "blocks": blocks, "imgs": imgs,
            "more": more.group(1) if more else None, "origin": {"name": bron.group(1), "url": bron.group(2)} if bron else None}


def follow(url):
    """Volledige tekst van de oorspronkelijke bron (bij korte doorverwijsberichten)."""
    md = track.fetch(url)
    if not md:
        return None
    art = parse_article(md, {"id": "x"}, url)
    if art and sum(len(b.get("x", "").split()) for b in art["blocks"]) >= 80:
        return art
    return None


def make_excerpt(blocks):
    p = next((b["x"] for b in blocks if b.get("t") == "p" and len(b.get("x", "")) > 60), "")
    p = re.sub(r"\*\*|(^|\s)_|_(\s|$)", lambda m: m.group(0).replace("*", "").replace("_", ""), p).replace("**", "")
    if len(p) > 200:
        p = p[:200].rsplit(" ", 1)[0] + "…"
    return p


# ---------------------------------------------------------------- main
def main():
    cfg = json.load(open(os.path.join(ROOT, "mi", "news_sources.json"), encoding="utf-8"))
    os.makedirs(DATA, exist_ok=True)
    store_p = os.path.join(DATA, "articles.json")
    store = json.load(open(store_p, encoding="utf-8")) if os.path.exists(store_p) else {"articles": []}
    have = {a["url"]: a for a in store["articles"]}
    seen = list(store.get("rejected", []))           # al gelezen en afgewezen: niet opnieuw ophalen
    seen_set = set(seen)
    if track.USE_CACHE and not os.environ.get("NEWS_ONLY"):
        have = {}
    added = 0
    only = os.environ.get("NEWS_ONLY", "").split(",") if os.environ.get("NEWS_ONLY") else None   # bv. NEWS_ONLY=plantum,es
    for src in cfg["sources"]:
        if only and src["id"] not in only:
            continue
        print("·", src["name"])
        links = list_links(src)
        cand = [(u, t) for u, t in links if u not in have and (track.USE_CACHE or u not in seen_set) and prefilter(t, src, u)][:999 if track.USE_CACHE else cfg["max_new_per_source"]]
        print(f"   {len(links)} links, {len(cand)} nieuw om te lezen")
        for url, ltitle in cand:
            md = track.fetch(url, extra=["--full-page"] if src.get("full_page") else None)
            art = parse_article(md, src, url) if md else None
            if not art:
                continue
            seen.append(url)                         # als hij wordt bewaard, haalt 'have' hem er toch uit
            if src.get("only_tomato") and not K_TOMATO.search(art["title"]):
                art["blocks"] = [b for b in art["blocks"] if b.get("t") == "p" and K_TOMATO.search(b["x"])]
            text = " ".join(b.get("x", "") for b in art["blocks"])
            via = None
            if src.get("follow_more") and art["more"] and len(text.split()) < 150:
                full = follow(art["more"])
                if full:
                    via = {"name": (art["origin"] or {}).get("name") or urllib.parse.urlparse(art["more"]).netloc, "url": art["more"]}
                    lead_img = [b for b in art["blocks"] if b["t"] == "img"][:1] if not any(b["t"] == "img" for b in full["blocks"]) else []
                    art["blocks"] = lead_img + full["blocks"]
                    art["imgs"] = art["imgs"] or full["imgs"]
                    art["author"] = art["author"] or full["author"]
                    text = " ".join(b.get("x", "") for b in art["blocks"])
            if not art["date"] and src.get("kind") == "seed":     # zonder datum weten we niet of het actueel is
                continue
            if art["date"] and art["date"] < (datetime.date.today() - datetime.timedelta(days=cfg.get("max_age_days", 120))).isoformat():
                continue
            if not relevant(art["title"], text, src) or re.search(r"promotional|advertorial|sponsored", art["author"] or "", re.I):
                continue
            if not art["imgs"] and not track.USE_CACHE:      # geen foto in de tekst: de deelafbeelding van de pagina
                og = og_image((via or {}).get("url") or url) or (og_image(url) if via else None)
                if og:
                    art["imgs"] = [og]
            a = {"id": src["id"] + "-" + hashlib.sha1(url.encode()).hexdigest()[:10], "source": src["id"],
                 "source_name": src["name"], "url": url, "title": art["title"], "date": art["date"],
                 "author": art["author"], "tags": tags_for(art["title"], text, src),
                 "lead": art["imgs"][0] if art["imgs"] else None, "blocks": art["blocks"],
                 "words": len(text.split()), "origin": via or art["origin"], "fetched": TODAY,
                 "lang": src.get("lang", "nl"), "excerpt": make_excerpt(art["blocks"])}
            have[url] = a
            added += 1
            print("   +", a["title"][:80])
    for u in [u for u, a in have.items() if re.search(r"promotional|advertorial|sponsored", a.get("author") or "", re.I) or not relevant(a["title"], " ".join(x.get("x", "") for x in a["blocks"]),
                                                               next((x for x in cfg["sources"] if x["id"] == a["source"]), {"id": ""}))]:
        del have[u]
    # ontdubbelen op titel (zustersites zoals GroentenNieuws en AGF.nl plaatsen hetzelfde bericht)
    seen_t = {}
    for u, a in sorted(have.items(), key=lambda kv: kv[1].get("fetched", "")):
        k = re.sub(r"[^a-z0-9]+", " ", a["title"].lower()).strip()
        if k in seen_t:
            del have[u]
            seen.append(u)
        else:
            seen_t[k] = u
    # ontdubbelen over talen heen (HortiDaily/FreshPlaza vertalen GroentenNieuws/AGF-berichten): eigennamen + getallen
    def keyset(t):
        t = re.sub(r"(?<=\d)[.,](?=\d{3})", "", t)
        return {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ0-9-]+", t) if (w[:1].isupper() and len(w) > 3) or re.fullmatch(r"\d{2,}", w)}
    nl = [a for a in have.values() if a.get("lang", "nl") == "nl"]
    for u, a in list(have.items()):
        if a.get("lang") != "en":
            continue
        ka = keyset(a["title"])
        for b in nl:
            da, db = a.get("date") or a["fetched"], b.get("date") or b["fetched"]
            if len(ka & keyset(b["title"])) >= 2 and abs((datetime.date.fromisoformat(da) - datetime.date.fromisoformat(db)).days) <= 7:
                del have[u]
                seen.append(u)
                break
    if not track.USE_CACHE:
        tries = 0
        for a in have.values():
            if not a.get("lead") and not a.get("og_tried") and tries < 60:
                tries += 1
                a["og_tried"] = TODAY
                og = og_image((a.get("origin") or {}).get("url") or a["url"]) or og_image(a["url"])
                if og:
                    a["lead"] = og
                    print("   🖼", a["title"][:70])
    arts = sorted(have.values(), key=lambda a: (a.get("date") or a["fetched"], a["fetched"]), reverse=True)[:cfg["keep"]]
    keep_urls = {a["url"] for a in arts}
    seen = [u for u in dict.fromkeys(seen) if u not in keep_urls][-4000:]
    json.dump({"updated": TODAY, "articles": arts, "rejected": seen}, open(store_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # opruimen: afbeeldingen die bij geen bericht meer horen
    used = {b["src"].split("/")[-1] for a in arts for b in a["blocks"] if b.get("t") == "img"} | \
           {a["lead"].split("/")[-1] for a in arts if a.get("lead")}
    if os.path.isdir(IMG):
        for f in os.listdir(IMG):
            if f not in used:
                os.remove(os.path.join(IMG, f))
    print(f"\nNieuws {TODAY}: {added} nieuw · {len(arts)} berichten bewaard")


if __name__ == "__main__":
    main()
