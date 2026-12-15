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
