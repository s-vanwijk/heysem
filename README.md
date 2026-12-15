# SemIQ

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

### Bayer (De Ruiter / Seminis)
De Ruiter en Seminis zijn merken van Vegetables by Bayer: De Ruiter voor de glastuinbouw, Seminis voor de vollegrond. Ze staan samen onder "Bayer (De Ruiter)", met per ras het merk als label. Bron: vegetables.bayer.com/nl/nl-nl/producten/tomaat.html.

## Taal (NL / EN)
Teksten van concurrenten en nieuws staan in de bron vaak in één taal. `data/mi/i18n.json` bevat voor elke tekst een Nederlandse en Engelse versie.
- Na een nieuwe meting: `python3 mi/i18n.py --todo` zet nieuwe teksten in `data/mi/i18n_todo.json`. Vertaal die en voeg ze toe met `python3 mi/i18n.py --merge bestand.json`.
- Ontbreekt een vertaling toch, dan vertaalt SemIQ de tekst zelf met Claude en onthoudt die in de browser.
- Volledige nieuwsberichten in een andere taal vertaalt SemIQ automatisch met Claude bij openen (met "Toon origineel").

## Social Media (verwijderd)
Op 15 december 2026 is de Social Media-pagina in zijn geheel verwijderd (posts, carrousels, video, hergebruiken, tab Ras, Canva-koppeling, Axia-stijlschakelaar en rasfoto's). Eerdere versies staan in de git-geschiedenis.

## SemIQ · delen met collega's
- Naam: **SemIQ** (was Hey Sem.AI).
- Begroeting met de voornaam van wie inlogt ("Goedemorgen, Jan!").
- Pagina **Beheer** (alleen voor de eigenaar): per collega instellen welke pagina's die ziet (Power BI, Concurrentrassen, Nieuws), plus een standaard voor iedereen.
  De rechten staan in de gedeelde opslag van het artifact (`access/map`); alleen de eigenaar kan ze wijzigen.
- Let op: dit verbergt pagina's in de app. De gegevens zelf zitten in de pagina; voor echt vertrouwelijke gegevens is een apart artifact nodig.

## Power BI-pagina
Werkruimtes (Sales, Operations, Research, Breeding), veelgestelde vragen, de datastroom (ABS / Axia Web → database → Power BI) en "Vraag het aan Claude" op basis van Sems uitleg.

## Home: nieuws en updates
- **Laatste tomatennieuws**: de 4 nieuwste berichten met het label Tomaat; wisselt elke 15 s. Wordt automatisch ververst na elke nieuwsrun.
- **Nieuwste updates van SemIQ**: automatisch uit de data (nieuwe berichten van de laatste ronde, wijzigingen in het rassenaanbod per concurrent), plus nieuwe functies uit de lijst `FEATURES` in `src/app.html`. Voeg daar een regel toe bij een nieuwe functie.
