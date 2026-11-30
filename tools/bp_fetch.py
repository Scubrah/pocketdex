"""Polite cached Bulbapedia wikitext fetcher. Usage: bp_fetch.py titles.txt
Batches up to 10 titles per api.php query, sequential, >=1.5s between requests.
Caches each page's wikitext in raw-bulbapedia/pages/<sha1>.json keyed by requested title."""
import sys, json, time, hashlib, os, urllib.request, urllib.parse
ROOT = os.path.join(os.path.dirname(__file__), '..', 'raw-bulbapedia')
PAGES = os.path.join(ROOT, 'pages')
API = 'https://bulbapedia.bulbagarden.net/w/api.php'
UA = 'PocketDexPersonalOffline/0.1 (single-user offline Pokemon reference; cached, 1 req per 1.5s)'
DELAY = float(os.environ.get('BP_DELAY', '1.5'))
def key(t): return os.path.join(PAGES, hashlib.sha1(t.encode()).hexdigest() + '.json')
def cached(t):
    p = key(t)
    return json.load(open(p)) if os.path.exists(p) else None
def fetch(titles):
    todo = [t for t in dict.fromkeys(titles) if not os.path.exists(key(t))]
    print(f'{len(todo)} to fetch', flush=True)
    for i in range(0, len(todo), 10):
        batch = todo[i:i+10]
        q = urllib.parse.urlencode({'action':'query','prop':'revisions','rvprop':'content|timestamp','rvslots':'main',
            'format':'json','formatversion':'2','redirects':'1','titles':'|'.join(batch)})
        for attempt in range(6):
            try:
                req = urllib.request.Request(API + '?' + q, headers={'User-Agent': UA, 'Accept-Encoding':'identity'})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.load(r); break
            except Exception as e:
                wait = 30 * (attempt + 1)
                print('error', e, 'sleep', wait, flush=True); time.sleep(wait)
        else:
            print('GIVING UP batch', batch, flush=True); continue
        qd = data['query']
        m = {}
        for n in qd.get('normalized', []): m[n['to']] = n['from']
        redir = {r['to']: r['from'] for r in qd.get('redirects', [])}
        bytitle = {}
        for p in qd['pages']:
            bytitle[p['title']] = p
        for t in batch:
            # resolve requested -> normalized -> redirect target
            norm = next((to for to, fr in m.items() if fr == t), t)
            final = next((to for to, fr in redir.items() if fr == norm), norm)
            p = bytitle.get(final)
            rec = {'requested': t, 'title': final, 'missing': True, 'content': None}
            if p and not p.get('missing') and p.get('revisions'):
                rev = p['revisions'][0]
                rec.update(missing=False, content=rev['slots']['main']['content'], timestamp=rev.get('timestamp'))
            json.dump(rec, open(key(t), 'w'), ensure_ascii=False)
        print(f'{i+len(batch)}/{len(todo)}', flush=True)
        time.sleep(DELAY)
if __name__ == '__main__':
    fetch([l.strip() for l in open(sys.argv[1]) if l.strip()])
