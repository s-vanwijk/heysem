# Hey Sem.AI — Product

Werkplatform voor Sem (Axia Vegetable Seeds) en collega's. Eén plek om werk te vinden én te doen.

## Gebruikers
- Sem: Power BI-dashboards, Market Intelligence, Social Media.
- Collega's: zelf posts maken, info vinden.

## Modules
- **Home** — begroeting op tijd van de dag, snelle toegang.
- **Power BI** — inhoud volgt (opzet staat).
- **Market Intelligence** — inhoud volgt (opzet staat).
- **Social Media** — kanaal kiezen → formaatadvies; foto/video + huisstijl-overlay; AI-tekstschrijver (Claude ingebouwd).

## Principes
- Zo min mogelijk tekst. Titels + korte toelichting.
- Tweetalig: NL / EN (dropdown rechtsboven, met vlag).
- Opgeleverd als Claude-artefact; broncode in deze repo.

## Open
- Definitieve kleuren (nu: fris groen + donkergroen).
- Axia-logo en huisstijl-templates voor de overlay.
- Inhoud Power BI en Market Intelligence.

## Update — Social Media v2
- **Axia-stijl-schakelaar** rechtsboven: beelden in Axia-huisstijl (logo, #003DA5 / #43B02A, Fira Sans, dubbele lijn uit het huisstijlboek) en AI schrijft als Axia. Uit = eigen huisstijl.
- Tabbladen: **Post · Carrousel · Video · Hergebruiken**.
- AI: thema's (Axia-standaard + eigen), soort post, type opening, regels tegen AI-taal, tekenteller per kanaal.
- Carrousel: 5 opbouwen, slides 1080×1350 met optionele coverfoto.
- Video: script met scènes, tekst in beeld en ondertitels (3–5 woorden).
- Bron logo: `assets/` (omgezet uit Axia_logo_CMYK.ai). Bouwen: `python3 build.py` → `index.html`.

## Update — Video (route A, kennis uit HyperFrames)
- Ondertitels: één regel per ondertitel, verdeeld over de video, pop-in animatie, `*woord*` = accent; "Ondertitels in video" vanuit het AI-script.
- Veilige zone (9:16): kop, logo en ondertitels blijven binnen 120–888 × 288–1248 px; stippellijn alleen in de preview.
- Hook in de eerste seconde: overlay schuift binnen 0,45 s in, nooit zwart of alleen logo.
- Eindbeeld (2,2 s) met logo en optionele tekst.
- Export met origineel geluid.
- Videoscript-AI kreeg tempo-, hook- en ondertitelregels.

## Update · Market Intelligence: concurrenten tomaat
- Pagina Market Intelligence toont het tomatenaanbod van Rijk Zwaan, Enza Zaden, Syngenta, BASF Nunhems en Hazera (De Ruiter: geen openbare lijst).
- Kerncijfers, segmentmatrix (klikbaar), wijzigingen per meting, doorzoekbare rassentabel met details, CSV-export, Claude-analyse.
- Data komt uit gedateerde metingen in `data/mi/tomato/`; wijzigingen worden per veld bijgehouden.

## Update · Social Media verwijderd
De Social Media-pagina is op verzoek volledig verwijderd. Hey Sem.AI bestaat nu uit Home, Power BI (binnenkort) en Market Intelligence.
