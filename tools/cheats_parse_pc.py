"""Parse pokemoncoders' Emerald page (cached HTML) into ordered text/code lines per cheat (accordion item)."""
import re, html, json, sys
from bs4 import BeautifulSoup
def lines_of(node):
    h = str(node)
    h = re.sub(r'(?is)<(script|style|noscript|svg|figure|img)\b.*?(</\1>|/?>)', '', h)
    h = re.sub(r'(?i)<br\s*/?>', '\n', h)
    h = re.sub(r'(?i)</(p|div|h\d|li|tr|pre|table|summary|ul|ol|blockquote)>', '\n', h)
    h = re.sub(r'(?i)<(td|th)[^>]*>', '\t', h)
    t = html.unescape(re.sub(r'<[^>]+>', '', h)).replace('\xa0', ' ')
    out = []
    for l in t.split('\n'):
        l = re.sub(r'[ ]+', ' ', l).strip(' ').strip('\t').strip()
        if l: out.append(l)
    return out
def parse(path):
    soup = BeautifulSoup(open(path, encoding='utf-8').read(), 'html.parser')
    art = soup.find('div', class_=re.compile('entry-content')) or soup
    res, sec2, sec3 = [], '', ''
    for el in art.find_all(['h2', 'h3', 'details']):
        if el.name == 'h2': sec2, sec3 = el.get_text(' ', strip=True), ''; continue
        if el.name == 'h3': sec3 = el.get_text(' ', strip=True); continue
        if el.find_parent('details'): continue
        summ = el.find('summary'); title = summ.get_text(' ', strip=True) if summ else ''
        summ.extract() if summ else None
        res.append(dict(section=sec3 or sec2, title=title, lines=lines_of(el)))
    return res
if __name__ == '__main__':
    r = parse(sys.argv[1]); json.dump(r, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False); print(len(r))
