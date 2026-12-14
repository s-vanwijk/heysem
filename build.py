"""Bouwt index.html uit src/app.html + assets (Axia-logo)."""
import json, urllib.parse, pathlib
root = pathlib.Path(__file__).parent
src = (root / 'src/app.html').read_text()
paths = json.loads((root / 'assets/axia-paths.json').read_text())
icon = (root / 'assets/axia-icon.svg').read_text()
icon_uri = 'data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(icon)
src = src.replace('/*AXIA_PATHS*/[]', json.dumps(paths, separators=(',', ':')).replace('<', '\\u003c'))
src = src.replace('src="assets/axia-icon.svg"', f'src="{icon_uri}"')
(root / 'index.html').write_text(src)
print('index.html', len(src), 'bytes')
