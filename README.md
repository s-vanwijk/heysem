# TomAIto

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
- Ontbreekt een vertaling toch, dan vertaalt TomAIto de tekst zelf met Claude en onthoudt die in de browser.
- Volledige nieuwsberichten in een andere taal vertaalt TomAIto automatisch met Claude bij openen (met "Toon origineel").

## Social Media (verwijderd)
Op 15 december 2026 is de Social Media-pagina in zijn geheel verwijderd (posts, carrousels, video, hergebruiken, tab Ras, Canva-koppeling, Axia-stijlschakelaar en rasfoto's). Eerdere versies staan in de git-geschiedenis.

## TomAIto · delen met collega's
- Naam: **TomAIto** (was TomAIto, daarvoor Hey Sem.AI); de letters IA staan in groen, zodat opvalt dat het op AI draait.
- Begroeting met de voornaam van wie inlogt ("Goedemorgen, Jan!").
- Pagina **Beheer** (alleen voor de eigenaar): per collega instellen welke pagina's die ziet (Power BI, Concurrentrassen, Nieuws), plus een standaard voor iedereen.
  De rechten staan in de gedeelde opslag van het artifact (`access/map`); alleen de eigenaar kan ze wijzigen.
- Let op: dit verbergt pagina's in de app. De gegevens zelf zitten in de pagina; voor echt vertrouwelijke gegevens is een apart artifact nodig.

## Power BI-pagina
Werkruimtes (Sales, Operations, Research, Breeding), veelgestelde vragen, de datastroom (ABS / Axia Web → database → Power BI) en "Vraag het aan Claude" op basis van Sems uitleg.

## Home: nieuws en updates
- **Laatste tomatennieuws**: de 4 nieuwste berichten met het label Tomaat; wisselt elke 15 s. Wordt automatisch ververst na elke nieuwsrun.
- **Nieuwste updates van TomAIto**: automatisch uit de data (nieuwe berichten van de laatste ronde, wijzigingen in het rassenaanbod per concurrent), plus nieuwe functies uit de lijst `FEATURES` in `src/app.html`. Voeg daar een regel toe bij een nieuwe functie.

## Marktdata (halfjaarlijkse marktcijfers)

- Pagina `#marktdata` in TomAIto. Twee periodes per jaar: H1 (deadline 30 juni) en H2 (deadline 31 december). De open periode is standaard gekozen; oudere periodes blijven terug te kijken en te corrigeren.
- Tabbladen: **Overzicht** (Heated · High Tech en Non Heated · Mid Tech per segment), **TOV HT**, **Cherry HT**, **Cocktail HT** (per land) en **Analyse & export**.
- Bij elk veld staat wat er in de vergelijkingsperiode stond (niet vooringevuld); een klik neemt die waarde over. Totalen en verschil in % worden berekend.
- Opslag: de database van het artifact (`md/<periode>/r/<rij>`), niet in deze repo. Lezen en schrijven alleen met de rol Bijdrager of hoger (regel `{path:"md",read:"interact",write:"interact"}`); de pagina is in Beheer per persoon aan te zetten en staat standaard uit.
- Analyse: vergelijkingstabel, vragen aan Claude over alle periodes, download als PowerPoint (PptxGenJS, met kernpunten van Claude, grafieken en alle tabellen) of Excel (SheetJS).
- Segmenten, landen en kolommen staan bovenaan het blok `Marktdata` in `src/app.html` (`MD_OV`, `MD_DT`). Een segment of land hernoemen geeft een nieuwe rij; oude cijfers blijven onder de oude naam bewaard.

## Architectuur (backend-review 17 dec 2026)

```mermaid
flowchart LR
  subgraph Bronnen
    W[Websites concurrenten] --> T
    N[Nieuwssites, EPPO, Euroseeds, Plantum] --> NW
  end
  T[mi/track.py<br/>rassen, ma 04:00] --> D[(data/ in repo)]
  NW[mi/news.py<br/>nieuws, dag 11:00] --> D
  I[mi/i18n.py<br/>NL/EN] --> D
  D --> B[build.py] --> H[index.html + news/img + assets]
  H --> A[Artifact TomAIto op claude.ai]
  A <--> DB[(Artifact-database<br/>access/map · md/periode/r/rij)]
  A --> C[Claude via sample<br/>vragen, vertalen, kernpunten]
  A --> X[PowerPoint / Excel downloads]
```

**Grenzen tussen onderdelen**
- *Batch* (Python, geplande taken): alles wat van internet komt. Schrijft alleen naar de repo en zet daarna een nieuwe versie van het artifact neer. Raakt de database nooit aan.
- *Artifact* (één HTML-pagina): toont de ingebakken data, leest en schrijft alleen in de artifact-database.
- *Database*: alleen gegevens die mensen zelf invullen (toegang, marktdata). Staat los van de pagina, dus een nieuwe versie wist niets.

**Datamodel (database)**

| Pad | Inhoud | Lezen | Schrijven |
|---|---|---|---|
| `access/map` | `{default:[pagina's], users:{<id>:{pages:[...]}}}` | iedereen met toegang | alleen eigenaar |
| `md/<periode>/r/<blok>--<rij>` | `ha, val, vol` (getal of null), `reg` of `vars, rem` (tekst), `label`, `custom`, `by, byName, at` | Bijdrager en hoger | Bijdrager en hoger |

Periode = `2026-H2`, `2027-H1`, … Rij-id = blok + genormaliseerde naam (een hernoemd land wordt een nieuwe rij). Opslaan schrijft alleen de gewijzigde velden (`update`), zodat twee mensen in dezelfde rij elkaar niet overschrijven; lege rijen worden niet aangemaakt.

**Toegang en beveiliging**
- Niet ingelogd (openbare link) of nog niet herkend: alleen Home met een inlogmelding, geen menu.
- Pagina's verbergen is een weergaveregel: rassen, nieuws en Power BI-uitleg zitten in de pagina zelf. Marktdata zit alleen in de database en is daar echt afgeschermd (Lezers krijgen geen rijen).
- Alle data van buiten (webpagina's, database, Claude) wordt als tekst ingevoegd (`esc`/`textContent`), nooit als HTML.

**Knelpunten en aandachtspunten**
- Scrapen loopt via de gratis Firecrawl-laag (met limiet). Afgewezen links worden onthouden (`rejected`) zodat ze niet dagelijks opnieuw gelezen worden.
- De geplande taken moeten de repo kunnen pushen; anders begint elke run met oude data. In de prompts staat dat de run de repo zelf koppelt (`add_repo`) als pushen faalt.
- `index.html` is ~1 MB door ingebakken nieuws en rassen; ruim binnen de grens van 16 MB. Bij veel groei: nieuws als los JSON-bestand laden.
- Geen wijzigingshistorie per veld in Marktdata (laatste wijziging + wie wel). Back-up: Excel-export per periode.

## Marktsignalen (voor Sales)

- Pagina `#market/signalen`, bovenaan in Market Intelligence. Sales deelt in een tekstvak wat ze in de markt horen, kiest een land of regio (eerst de belangrijkste landen, dan Europa en Wereldwijd, dan de rest) en dient in. De naam van de invuller komt er automatisch bij.
- Na indienen verschijnt "AI is aan het nadenken" en maakt Claude er een inzicht van: titel, wat het betekent voor Axia, vervolgstap, categorie en impact. Eerdere signalen gaan als context mee.
- "Wat valt op?" vat alle (gefilterde) signalen samen; die samenvatting wordt niet opgeslagen.
- Opslag per persoon: `sig/<uid>` (naam) en `sig/<uid>/e/<id>` met `text, country, by, byName, at, ai{...}`. Regels `{path:"sig",read:"interact",write:"owner"}` en `{path:"sig/{self}",read:"interact",write:"interact"}`: iedereen met de rol Bijdrager leest alles, maar de database laat alleen de invuller (en de eigenaar) een signaal wijzigen of verwijderen.
- Opmerkingen: `sig/<uid>/c/<id>` met `on` (signaal-id), `onUid`, `text`, `by`, `byName`, `at`, en `dup:true` als het een gelijk signaal was. Alleen de schrijver en de eigenaar kunnen een opmerking verwijderen.
- Dubbele meldingen: vóór indienen vergelijkt Claude de nieuwe melding met de laatste 150 signalen. Alleen bij inhoudelijk dezelfde gebeurtenis (niet alleen dezelfde klant) volgt een pop-up: als opmerking toevoegen, toch los indienen of annuleren.
- Beheer: wie TomAIto opent met minimaal de rol Bijdrager, meldt zich aan in `people/<uid>` (naam, laatst geopend) en verschijnt vanzelf in Beheer. Regels `{path:"people",read:"owner",write:"owner"}` en `{path:"people/{self}",read:"interact",write:"interact"}`. Lezers kunnen niets opslaan; die voeg je toe via zoeken.

## Securitycheck (18 dec 2026)

Getoetst met de aanpak van de skill `cloud-security` (minimale rechten, publieke blootstelling, datalekken, geheimen). TomAIto gebruikt geen AWS/Azure/GCP, dus de scantool zelf is niet van toepassing.

| Onderdeel | Bevinding | Status |
|---|---|---|
| GitHub-repo `s-vanwijk/heysem` | **Publiek**: code, `index.html` met rassen, nieuws, Power BI-werkruimtelinks en FAQ zijn voor iedereen te lezen | Advies: repo privé maken (eigenaar) |
| Geheimen (sleutels, wachtwoorden) | Geen gevonden in code of geschiedenis | OK |
| Databaseregels | Marktdata en Marktsignalen alleen voor Bijdragers; signalen en opmerkingen alleen door invuller of eigenaar te wijzigen; `people` alleen door eigenaar te lezen; `access` alleen door eigenaar te schrijven | OK |
| Openbare link / niet ingelogd | Alleen Home met inlogmelding | OK |
| Data van buiten in de pagina | Altijd als tekst ingevoegd (`esc`/`textContent`) | OK |
| Externe bibliotheken (Excel, PowerPoint) | Vaste versie, nu met SRI-vingerafdruk | Opgelost |
| AI | Draait op het eigen Claude-account van de gebruiker; antwoorden worden als tekst getoond | OK |
| Marktdata binnen een periode | Elke Bijdrager kan alle rijen wijzigen (bewust: samen invullen); geen geschiedenis per veld | Aandachtspunt |
