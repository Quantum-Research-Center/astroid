"""Check generated pages, assets, and local fragment links."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parents[1]/'dist'
pages={p:BeautifulSoup(p.read_text(),'html.parser') for p in root.rglob('*.html')}
errors=[]
for path,soup in pages.items():
    if len(soup.find_all('h1'))!=1: errors.append(f'{path.name}: expected one h1')
    ids=[x['id'] for x in soup.find_all(id=True)]
    if len(ids)!=len(set(ids)): errors.append(f'{path.name}: duplicate ids')
    for tag in soup.select('[href], [src]'):
        link=urlsplit(tag.get('href',tag.get('src','')))
        if link.scheme or link.netloc: continue
        dest=path.parent/unquote(link.path) if link.path else path
        dest=dest.resolve()
        if dest.is_dir(): dest=dest/'index.html'
        if not dest.exists(): errors.append(f'{path.name}: missing {link.path}')
        elif link.fragment and dest in pages and not pages[dest].find(id=unquote(link.fragment)):
            errors.append(f'{path.name}: missing fragment {link.path}#{link.fragment}')
    for img in soup.find_all('img'):
        if not img.get('alt'): errors.append(f'{path.name}: missing image alt text')
print('\n'.join(errors[:60]))
print(f'Checked {len(pages)} pages; {len(errors)} errors')
raise SystemExit(bool(errors))
