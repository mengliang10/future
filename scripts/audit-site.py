from pathlib import Path
from bs4 import BeautifulSoup
from site_links import resolve_link
from collections import Counter
import json, hashlib

root = Path('dist')
broken = Counter()
sourceissues = []
pages = 0
assets_checked = 0
external_urls = set()
base = '/future'

for p in root.rglob('*.html'):
    pages += 1
    s = BeautifulSoup(p.read_text(encoding='utf-8', errors='ignore'), 'html.parser')
    page = base + '/' + p.relative_to(root).as_posix()
    if page.endswith('/index.html'):
        page = page[:-len('index.html')]
    for element in s.select('[href], [src]'):
        for attribute in ('href', 'src'):
            raw = element.get(attribute)
            if not raw or not isinstance(raw, str):
                continue
            kind, _, error = resolve_link(root, page, raw)
            if kind == 'external':
                external_urls.add(raw)
            if kind == 'internal' and element.name != 'a':
                assets_checked += 1
            if error:
                broken[f'{page} -> {raw} ({error})'] += 1
if not pages:
    raise SystemExit("No built HTML pages found in dist/. Run npm run build first.")
manifest = json.loads(Path('qa/import-manifest.json').read_text())
for entry in manifest['records']:
    if not entry.get('source'):
        continue
    download = Path('public/source') / entry['source']
    if not download.exists() or hashlib.sha256(download.read_bytes()).hexdigest() != entry['sourceHash']:
        sourceissues.append(entry['source'])

report = {
    'htmlPages': pages,
    'assetReferencesChecked': assets_checked,
    'externalLinksInventoried': len(external_urls),
    'externalLinks': sorted(external_urls),
    'brokenInternalPaths': dict(broken),
    'originalDownloadHashMismatches': sourceissues,
    'sourceCommit': manifest['sourceCommit']
}

Path('qa/site-audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
raise SystemExit(bool(broken or sourceissues))
