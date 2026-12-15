# Hey Sem.AI

Werkplatform voor Power BI, Market Intelligence en Social Media. Eén HTML-bestand (`index.html`), gepubliceerd als Claude-artefact.

- `PRODUCT.md` — wat het platform is en wat nog open staat
- `DESIGN.md` — typografie, kleuren, vormen
- `.claude/skills/impeccable` — design-skill (Impeccable)

## Market Intelligence · concurrent tomatenaanbod

Volgt de openbare tomatenrassenlijsten van concurrenten (NL / NW-Europa, glas) en laat zien wat er verandert.

| Bestand | Wat |
|---|---|
| `mi/sources.json` | Concurrenten en hun rassenpagina's |
| `mi/track.py` | Haalt de lijsten op met Firecrawl, zet ze om naar één formaat, vergelijkt met de vorige meting |
| `data/mi/tomato/snapshots/JJJJ-MM-DD.json` | Eén meting: alle rassen met details |
| `data/mi/tomato/changes.json` | Wijzigingslog: nieuw, verdwenen, gewijzigd (per veld) |

Nieuwe meting (bijv. wekelijks):

```bash
python3 mi/track.py && python3 build.py
```

Daarna committen en het artifact opnieuw publiceren. `python3 mi/track.py --cache` verwerkt de laatst opgehaalde pagina's opnieuw zonder iets op te halen.
Faalt een bron, dan blijft de vorige meting van dat bedrijf staan (zodat niet alles als "verdwenen" verschijnt).
Opgehaalde pagina's staan in `.firecrawl/` (niet in git).

### Eigen Axia-rassen
`mi/sources.json` bevat Axia (`"own": true`). De rassen komen van axiaseeds.com (segmentpagina's → raspagina's) en staan naast die van concurrenten, met per concurrentras een Axia-alternatief.

## Market Intelligence · nieuws

`mi/news.py` haalt nieuws op van de bronnen in `mi/news_sources.json` (Rijk Zwaan, GroentenNieuws, TomatoNews, Goedemorgen Tomaat). Het script:
- kiest berichten over tomaten, telers, kassenbouw, veredeling en concurrenten;
- leest het volledige bericht met datum, schrijver en bron (bij korte doorverwijzingen ook de oorspronkelijke bron);
- downloadt de afbeeldingen naar `news/img/` (max. 1200 px breed);
- bewaart alles in `data/mi/news/articles.json`; bij een volgende run komen alleen nieuwe berichten erbij.

```bash
python3 mi/news.py && python3 build.py
```

Publiceren: `index.html` plus alle bestanden in `news/img/`.
