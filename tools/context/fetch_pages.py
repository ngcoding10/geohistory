"""Polite, rule-9-checked fetcher for write-up sources (tools/curated/writeups/about.json, rule 9).

Before any page is fetched, the site's robots.txt is read (cached in tools/cache/robots/) and the page is refused when
  - robots.txt declares 'Content-Signal: ... ai-input=no' for '*', for our User-Agent or for one of Anthropic's agents;
  - robots.txt disallows the path for '*' (or our User-Agent when it is named), except a documented API used as its
    documentation says (the Wikimedia REST API, /api/rest_v1/ and /w/rest.php/v1/page/, with slow requests);
  - robots.txt names one of Anthropic's agents (ClaudeBot, Claude-User, Claude-SearchBot, Claude-Web, anthropic-ai)
    and disallows the path for it: the pages are read by Claude, so a block on Claude covers this use;
  - robots.txt itself is refused (401/403: the site refuses our honest User-Agent; no browser disguise is used) or
    unreachable (5xx or a network error: RFC 9309 says to assume everything is disallowed).
A missing robots.txt (404/410) allows everything.

Requests use one honest generic User-Agent, one at a time, at least --delay seconds apart (default 12) per site, also
across processes and git worktrees (a lock file per site in ~/.cache/geohistory/fetch/). After a 429 or 503 every
process leaves that site alone for the Retry-After time or 90 s, whichever is longer, doubling up to 15 minutes, and
the request is tried again (at most 6 tries). 401/403 and bot checks are never retried.

Usage:
  python3 tools/context/fetch_pages.py --check URL [URL ...]      print the verdict for each URL, fetch no page
  python3 tools/context/fetch_pages.py JOBS.json --out DIR [--delay S]
      JOBS.json: [{"name": "wp_omdurman", "url": "https://..."}, ...], processed in order. Saves DIR/name.raw (body),
      DIR/name.meta.json (url, final url, status, time; 'refused' with the reason when rule 9 refuses it) and, for
      HTML or plain text, DIR/name.txt (blocks on their own lines; scripts, styles, reference markers, navboxes
      dropped). A job whose .meta.json already records status 200 is skipped. A job may carry "range":
      "bytes=A-B" (sent as a Range header, for one part of a large file such as a Wikipedia dump stream; the
      answer 206 counts as done) and "timeout" in seconds (default 60).
"""
import fcntl
import html.parser
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHARED = os.path.expanduser('~/.cache/geohistory/fetch')   # shared by every worktree and process on this machine
ROBOTS = os.path.join(SHARED, 'robots')
UA = 'historical-map-research/1.0 (non-commercial)'   # generic: no names or contact details in requests
TOKEN = 'historical-map-research'
CLAUDE = ('claudebot', 'claude-user', 'claude-searchbot', 'claude-web', 'anthropic-ai')
# the Wikimedia REST API (a title that redirects is served from /w/rest.php/v1/page/, the same API)
API_OK = re.compile(r'^https://[a-z\-]+\.(wikipedia|wikisource)\.org/(api/rest_v1/|w/rest\.php/v1/page/)')
CA = '/root/.ccr/ca-bundle.crt'
CTX = ssl.create_default_context(cafile=CA) if os.path.exists(CA) else ssl.create_default_context()
ROBOTS_MAX_AGE = 7 * 86400


def _space(host, delay):
    """Wait until at least `delay` seconds have passed since the last request to this host by any process, and
    until any cool-down set after a 429 or 503 (_cool) is over."""
    os.makedirs(SHARED, exist_ok=True)
    with open(os.path.join(SHARED, host + '.lock'), 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            last, until = (list(map(float, f.read().split())) + [0.0, 0.0])[:2]
        except ValueError:
            last, until = 0.0, 0.0
        wait = max(last + delay, until) - time.time()
        if wait > 0:
            time.sleep(wait)
        f.seek(0)
        f.truncate()
        f.write(f'{time.time()} {until}')
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def _cool(host, seconds):
    """After a 429 or 503: no process sends this host anything for `seconds`."""
    os.makedirs(SHARED, exist_ok=True)
    with open(os.path.join(SHARED, host + '.lock'), 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            last, until = (list(map(float, f.read().split())) + [0.0, 0.0])[:2]
        except ValueError:
            last, until = 0.0, 0.0
        f.seek(0)
        f.truncate()
        f.write(f'{last} {max(until, time.time() + seconds)}')
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def _get(url, timeout=60, rng=None):
    h = {'User-Agent': UA, 'Accept-Encoding': 'identity'}
    if rng:
        h['Range'] = rng
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=timeout) as r:
            return r.status, r.geturl(), dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:  # noqa: BLE001
            body = b''
        return e.code, url, dict(e.headers or {}), body
    except Exception as e:  # noqa: BLE001
        return -1, url, {'error': repr(e)}, b''


def robots_txt(host):
    """(status, text) of https://host/robots.txt, cached for a week. status -1 = network error."""
    os.makedirs(ROBOTS, exist_ok=True)
    path = os.path.join(ROBOTS, host + '.json')
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < ROBOTS_MAX_AGE:
        c = json.load(open(path))
        if c['status'] != -1:
            return c['status'], c['text']
    _space(host, 2)
    st, _, _, body = _get(f'https://{host}/robots.txt', timeout=30)
    text = body.decode('utf-8', 'replace') if st == 200 else ''
    json.dump({'status': st, 'text': text, 'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())},
              open(path, 'w'), ensure_ascii=False)
    return st, text


def groups(text):
    """robots.txt groups: [{'ua': [...], 'rules': [(allow|disallow, pattern)], 'cs': [content signals]}]."""
    gs, cur, last_ua = [], None, False
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        k, v = line.split(':', 1)
        k, v = k.strip().lower(), v.strip()
        if k == 'user-agent':
            if not last_ua:
                cur = {'ua': [], 'rules': [], 'cs': []}
                gs.append(cur)
            cur['ua'].append(v.lower())
            last_ua = True
            continue
        last_ua = False
        if cur is None:
            if k == 'content-signal':   # a signal before any group applies to everyone
                gs.append({'ua': ['*'], 'rules': [], 'cs': [v]})
            continue
        if k in ('allow', 'disallow'):
            cur['rules'].append((k, v))
        elif k == 'content-signal':
            cur['cs'].append(v)
    return gs


def _named(g, agent):
    return any(a != '*' and (a == agent or a in agent) for a in g['ua'])


def _pick(gs, agent):
    """The groups that apply to an agent: those naming it, else the '*' groups. (groups, named?)"""
    m = [g for g in gs if _named(g, agent)]
    return (m, True) if m else ([g for g in gs if '*' in g['ua']], False)


def _rx(pat):
    s = re.escape(pat).replace(r'\*', '.*')
    if s.endswith(r'\$'):
        s = s[:-2] + '$'
    return re.compile(s)


def _allowed(rules, path):
    best = None
    for k, v in rules:
        if v and _rx(v).match(path):
            if best is None or len(v) > len(best[1]) or (len(v) == len(best[1]) and k == 'allow'):
                best = (k, v)
    return best is None or best[0] == 'allow', best


def _no_ai_input(signals):
    return any('ai-input=no' in s.replace(' ', '').lower() for s in signals)


def verdict(url):
    """(ok, reason) for using this page as AI input under rule 9."""
    u = urllib.parse.urlsplit(url)
    host, path = u.hostname, (u.path or '/') + ('?' + u.query if u.query else '')
    st, text = robots_txt(host)
    if st in (404, 410):
        return True, 'no robots.txt'
    if st in (401, 403):
        return False, f'robots.txt refused our User-Agent ({st})'
    if st != 200:
        return False, f'robots.txt unreachable ({st}): treated as disallowing everything'
    gs = groups(text)
    mine, _ = _pick(gs, TOKEN)
    if _no_ai_input([s for g in mine for s in g['cs']]):
        return False, "Content-Signal ai-input=no"
    ok, rule = _allowed([r for g in mine for r in g['rules']], path)
    if not ok and not API_OK.match(url):
        return False, f'disallowed for our User-Agent by "{rule[0]}: {rule[1]}"'
    for a in CLAUDE:
        g, named = _pick(gs, a)
        if not named:
            continue
        if _no_ai_input([s for x in g for s in x['cs']]):
            return False, f'Content-Signal ai-input=no for {a}'
        ok, rule = _allowed([r for x in g for r in x['rules']], path)
        if not ok:
            return False, f'disallowed for {a} by "{rule[0]}: {rule[1]}"'
    return True, 'allowed'


DROP_TAGS = {'script', 'style', 'noscript', 'link', 'meta', 'head'}
DROP_CLASS = re.compile(r'(^|\s)(reference|mw-references-wrap|reflist|navbox|navbox-styles|metadata|mw-editsection|'
                        r'sistersitebox|noprint|mw-jump-link|vector-|mw-portlet|catlinks|printfooter|toc|'
                        r'mw-cite-backlink|ws-noexport|wst-header)(\s|$)')
BLOCK = {'p', 'div', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'br', 'section', 'table', 'dd', 'dt',
         'blockquote', 'caption', 'figcaption', 'ul', 'ol', 'pre'}
VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'wbr', 'col', 'source', 'area', 'base'}


class _Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.skip:
            if tag not in VOID:
                self.skip.append(tag)
            return
        if tag in DROP_TAGS or DROP_CLASS.search(a.get('class') or '') or a.get('role') == 'navigation' \
                or a.get('id') in ('mw-navigation', 'footer', 'mw-head', 'mw-panel', 'siteSub', 'jump-to-nav'):
            if tag not in VOID:
                self.skip.append(tag)
            return
        if tag in BLOCK:
            self.out.append('\n')
        if tag in ('h1', 'h2', 'h3', 'h4'):
            self.out.append('## ')
        if tag in ('td', 'th'):
            self.out.append(' | ')

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
            elif tag in self.skip:
                while self.skip and self.skip.pop() != tag:
                    pass
            return
        if tag in BLOCK:
            self.out.append('\n')

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


def to_text(body):
    p = _Text()
    p.feed(body)
    t = ''.join(p.out)
    t = re.sub(r'[ \t\r\f\v]+', ' ', t)
    t = re.sub(r' *\n *', '\n', t)
    return re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'


def run(jobs, out, delay):
    os.makedirs(out, exist_ok=True)
    for j in jobs:
        name, url = j['name'], j['url']
        mp = os.path.join(out, name + '.meta.json')
        if os.path.exists(mp) and json.load(open(mp)).get('status') in (200, 206):
            continue
        ok, why = verdict(url)
        if not ok:
            json.dump({'name': name, 'url': url, 'status': None, 'refused': why}, open(mp, 'w'), ensure_ascii=False, indent=1)
            print(f'{name}: REFUSED ({why})', flush=True)
            continue
        wait, tries, host = 90, 0, urllib.parse.urlsplit(url).hostname
        while True:
            _space(host, delay)
            st, final, hdr, body = _get(url, j.get('timeout', 60), j.get('range'))
            tries += 1
            if st in (429, 503) and tries < 6:
                ra = hdr.get('Retry-After') or hdr.get('retry-after')
                w = max(int(ra) if ra and ra.isdigit() else 0, wait)
                print(f'{name}: {st}, every process waits {w} s', flush=True)
                _cool(host, w)
                wait = min(wait * 2, 900)
                continue
            break
        ctype = hdr.get('Content-Type') or hdr.get('content-type') or ''
        meta = {'name': name, 'url': url, 'final': final, 'status': st, 'ctype': ctype,
                'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'bytes': len(body), 'note': j.get('note')}
        if j.get('range'):
            meta['range'] = j['range']
        if final != url:
            ok2, why2 = verdict(final)
            if not ok2:
                meta.update(status=None, refused=f'redirected to {final}: {why2}')
                json.dump(meta, open(mp, 'w'), ensure_ascii=False, indent=1)
                print(f'{name}: REFUSED after redirect ({why2})', flush=True)
                continue
        with open(os.path.join(out, name + '.raw'), 'wb') as f:
            f.write(body)
        if st == 200 and ('html' in ctype or body[:200].lstrip().lower().startswith((b'<!doctype', b'<html'))):
            raw = body.decode('utf-8', 'replace')
            txt = to_text(raw)
            m = re.search(r'Special:Redirect/revision/(\d+)', raw)
            if m:
                meta['rev'] = m.group(1)
            with open(os.path.join(out, name + '.txt'), 'w', encoding='utf-8') as f:
                f.write(txt)
            meta['text_chars'] = len(txt)
        elif st == 200 and ('text/plain' in ctype or url.endswith('.txt')):
            with open(os.path.join(out, name + '.txt'), 'w', encoding='utf-8') as f:
                f.write(body.decode('utf-8', 'replace'))
            meta['text_chars'] = len(body)
        json.dump(meta, open(mp, 'w'), ensure_ascii=False, indent=1)
        print(f'{name}: {st} {len(body)} bytes {meta.get("rev") or ""} {final if final != url else ""}', flush=True)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
        return
    if a[0] == '--check':
        bad = 0
        for url in a[1:]:
            ok, why = verdict(url)
            bad += not ok
            print(('ok      ' if ok else 'REFUSED ') + url + '  (' + why + ')')
        sys.exit(1 if bad else 0)
    jobs = json.load(open(a[0]))
    out = a[a.index('--out') + 1] if '--out' in a else sys.exit('--out DIR is required')
    delay = float(a[a.index('--delay') + 1]) if '--delay' in a else 12.0
    run(jobs, out, delay)


if __name__ == '__main__':
    main()
