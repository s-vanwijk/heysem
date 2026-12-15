"""Bouwt index.html uit src/app.html + assets (Axia-logo)."""
import json, urllib.parse, pathlib
root = pathlib.Path(__file__).parent
src = (root / 'src/app.html').read_text()
paths = json.loads((root / 'assets/axia-paths.json').read_text())
icon = (root / 'assets/axia-icon.svg').read_text()
icon_uri = 'data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(icon)
src = src.replace('/*AXIA_PATHS*/[]', json.dumps(paths, separators=(',', ':')).replace('<', '\\u003c'))
src = src.replace('src="assets/axia-icon.svg"', f'src="{icon_uri}"')
# Market Intelligence: laatste meting + wijzigingslog
mi_dir = root / 'data/mi/tomato'
snaps = sorted((mi_dir / 'snapshots').glob('*.json'))
if snaps:
    snap = json.loads(snaps[-1].read_text())
    ch = json.loads((mi_dir / 'changes.json').read_text())
    srcs = json.loads((root / 'mi/sources.json').read_text())
    mi = {'date': snap['date'], 'dates': ch['dates'], 'log': ch['log'], 'status': snap['status'],
          'competitors': [{'id': c['id'], 'name': c['name'], **({'own': True} if c.get('own') else {})} for c in srcs['competitors']],
          'varieties': snap['varieties']}
    src = src.replace('/*MI_DATA*/null', json.dumps(mi, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
# Market Intelligence: nieuws (afbeeldingen staan los in news/img/)
news_p = root / 'data/mi/news/articles.json'
if news_p.exists():
    src = src.replace('/*NEWS_DATA*/null', json.dumps({k: v for k, v in json.loads(news_p.read_text()).items() if k != 'rejected'}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
i18n_p = root / 'data/mi/i18n.json'
if i18n_p.exists():
    src = src.replace('/*MI_I18N*/{}', json.dumps(json.loads(i18n_p.read_text()), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
(root / 'index.html').write_text(src)
print('index.html', len(src), 'bytes')
