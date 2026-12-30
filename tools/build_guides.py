"""The guides (guides/<slug>.html and guides/index.html) from tools/curated/guides/*.md, and the one menu and footer
of every plain English page (about, contact, privacy, terms, sources, 404).

    python3 tools/build_guides.py            # write
    python3 tools/build_guides.py --check    # only report what is out of date or broken (exit 1 if anything is)

A guide's file starts with "key: value" lines (title, seo, desc, short, group), then a blank line, then the text in a
small Markdown: ## headings, - lists, | tables |, **bold**, [links](url), a figure on its own line
![alt](name | caption) (name: guides/img/<name>.webp from tools/guide_maps.cjs, or a path), "bars:" with
"- label | percent | text" lines, and at the end "sources:" with "- Title | URL" lines.
Every link inside the site is checked: a page or picture that is missing is an error.
Run tools/build_assets.py afterwards when css/page.css has changed (this script stamps its own pages).
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from site_url import SITE_URL, ES_SITE_URL  # noqa: E402

SRC = os.path.join(ROOT, 'tools', 'curated', 'guides')
OUT = os.path.join(ROOT, 'guides')
PUBLISHED = '2026-12-30'   # the day the first guides were published
GROUPS = [('Empires', 'How large they were, how they grew and how they ended.'),
          ('Turning points', 'Years after which the map looked different.'),
          ('How maps work', 'Reading old maps, and what ours gets wrong.')]
ORDER = ['largest-empires', 'mongol-empire', 'scramble-for-africa', 'end-of-empires',
         'fall-of-constantinople', 'peace-of-westphalia', 'germany-and-italy', 'four-empires-that-vanished',
         'how-old-are-todays-borders', 'how-to-read-a-historical-map', 'where-this-map-is-wrong', 'history-map-in-the-classroom']
esc = lambda s: html.escape(s, quote=True)


# ---- the menu and the footer of every plain page (tools/build_pages.cjs has the same for the era pages)
def header(cur, up='', es=None):
    link = lambda href, text, key: f'<a href="{up}{href}"{" aria-current=" + chr(34) + "page" + chr(34) if cur == key else ""}>{text}</a>'
    lang = f'<a class="lang" href="{ES_SITE_URL}{es}" hreflang="es" lang="es" title="Versión en español">ES</a>' if es is not None else ''
    return (f'<header class="top"><div class="in"><a class="logo" href="{up or "./"}"><img src="{up}assets/icon.svg" alt="" width="28" height="28">GeoHistory</a>'
            f'<nav aria-label="Site">{link("guides/index.html", "Guides", "guides")}{link("pages/index.html", "Eras and regions", "eras")}'
            f'{link("about.html", "About", "about")}{link("contact.html", "Contact", "contact")}{lang}<a class="cta" href="{up or "./"}">Open the map</a></nav></div></header>')


FOOT = [('', 'The map'), ('guides/index.html', 'Guides'), ('pages/index.html', 'Eras and regions'), ('sources.html', 'Sources and credits'),
        ('about.html', 'About'), ('contact.html', 'Contact'), ('privacy.html', 'Privacy policy'), ('terms.html', 'Terms of service')]


def footer(up=''):
    return '<footer>' + ''.join(f'<a href="{(up + h) or "./"}">{t}</a>' for h, t in FOOT) + '</footer>'


# ---- the small Markdown
def inline(t):
    t = esc(t).replace('&#x27;', "'")
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{m[2]}"{ext(m[2])}>{m[1]}</a>', t)


def ext(url):
    return ' rel="noopener"' if url.startswith('http') else ''


def blocks(body, title):
    out, lines, i, figs = [], body.split('\n'), 0, 0
    sources = []
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
        elif ln.startswith('## '):
            t = ln[3:]
            out.append(f'<h2 id="{slugify(t)}">{inline(t)}</h2>')
            i += 1
        elif ln.startswith('!['):
            m = re.fullmatch(r'!\[([^\]]*)\]\(([^ |]+) \| (.*)\)', ln)
            if not m:
                sys.exit(f'{title}: bad figure {ln}')
            src = m[2] if '/' in m[2] else f'img/{m[2]}.webp'
            figs += 1
            load = '' if figs == 1 else ' loading="lazy" decoding="async"'
            out.append(f'<figure class="mapfig"><img src="{src}" width="1200" height="750" alt="{esc(m[1])}"{load}>'
                       f'<figcaption>{inline(m[3])} <span class="credit">Map: GeoHistory. {credit(m[2])}</span></figcaption></figure>')
            i += 1
        elif ln in ('bars:', 'sources:') or ln.startswith('- '):
            kind = ln if ln.endswith('s:') else ''
            i += 1 if kind else 0
            items = []
            while i < len(lines) and lines[i].startswith('- '):
                items.append(lines[i][2:].strip())
                i += 1
            if kind == 'bars:':
                rows = [[x.strip() for x in it.split('|')] for it in items]
                top = max(float(r[1]) for r in rows)
                out.append('<ul class="bars">' + ''.join(f'<li><span class="bl">{inline(a)}</span><span class="bt"><i style="width:{float(b) / top * 100:.0f}%"></i></span><span class="bv">{inline(c)}</span></li>' for a, b, c in rows) + '</ul>')
            elif kind == 'sources:':
                sources = [[x.strip() for x in it.rsplit(' | ', 1)] for it in items]
            else:
                out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ul>')
        elif ln.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            head, body_rows = rows[0], rows[2:]
            out.append('<div class="tablewrap"><table><thead><tr>' + ''.join(f'<th scope="col">{inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in body_rows) + '</tbody></table></div>')
        else:
            out.append(f'<p>{inline(ln)}</p>')
            i += 1
    return out, sources


def credit(name):
    y = int(re.search(r'(\d+)(?:\.webp)?$', name)[1])
    return 'Borders from Natural Earth and Cliopatria.' if y >= 1886 else 'Borders from Cliopatria (Seshat, CC BY 4.0), approximate.'


def slugify(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def load():
    out = {}
    for f in sorted(os.listdir(SRC)):
        if not f.endswith('.md'):
            continue
        with open(os.path.join(SRC, f), encoding='utf-8') as fh:
            head, body = fh.read().split('\n\n', 1)
        g = dict(ln.split(': ', 1) for ln in head.split('\n'))
        g['slug'], g['body'] = f[:-3], body
        g['blocks'], g['sources'] = blocks(body, f)
        g['words'] = len(re.sub(r'<[^>]+>', ' ', ' '.join(g['blocks'])).split())
        m = re.search(r'!\[[^\]]*\]\(([^ |]+)', body)
        g['pic'] = None if not m else (m[1].replace('../', '') if '/' in m[1] else f'guides/img/{m[1]}.webp')
        out[g['slug']] = g
    if sorted(out) != sorted(ORDER):
        sys.exit(f'guides and ORDER differ: {set(out) ^ set(ORDER)}')
    return [out[s] for s in ORDER]


def css():
    with open(os.path.join(ROOT, 'css', 'page.css'), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def head(title, desc, file, image, ld, kind='article'):
    url = f'{SITE_URL}guides/{file}'
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="object-src 'none'; base-uri 'self'; form-action 'self'">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="{kind}">
  <meta property="og:site_name" content="GeoHistory">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE_URL}{image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{SITE_URL}{image}">
  <link rel="icon" type="image/png" sizes="32x32" href="../assets/favicon-32.png">
  <link rel="icon" type="image/svg+xml" href="../assets/icon.svg">
  <link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
  <link rel="stylesheet" href="../css/page.css?v={css()}">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
  <script defer src="../analytics.js"></script>
</head>'''


ORG = {'@type': 'Organization', 'name': 'GeoHistory', 'url': SITE_URL}
AD = '<div class="ad-slot" data-slot="guide-{}" aria-hidden="true"></div>'   # hidden until ads are switched on (analytics.js)
nice = lambda d: datetime.date.fromisoformat(d).strftime('%-d %B %Y')


def card(g, h='h3'):
    img = f'<img src="../{g["pic"]}" width="1200" height="750" alt="" loading="lazy" decoding="async">' if g['pic'] else ''
    return f'<li><a class="gcard" href="{g["slug"]}.html">{img}<{h}>{esc(g["title"])}</{h}><p>{esc(g["short"])}</p></a></li>'


def guide_html(g, guides, pub):
    file = g['slug'] + '.html'
    url = f'{SITE_URL}guides/{file}'
    image = g['pic'] or 'assets/share.png'
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': g['title'], 'description': g['desc'], 'image': [SITE_URL + image],
           'mainEntityOfPage': url, 'datePublished': pub, 'dateModified': g.get('updated', pub), 'inLanguage': 'en', 'author': ORG, 'publisher': ORG},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': 'GeoHistory', 'item': SITE_URL},
              {'@type': 'ListItem', 'position': 2, 'name': 'Guides', 'item': f'{SITE_URL}guides/index.html'},
              {'@type': 'ListItem', 'position': 3, 'name': g['title'], 'item': url}]}]
    b = g['blocks']
    k = next((n for n, x in enumerate(b) if x.startswith('<h2') and n), len(b))   # the text before the first heading
    src = '' if not g['sources'] else ('<section class="srcs"><h2 id="sources">Sources</h2><ul>'
                                       + ''.join(f'<li><a href="{u}"{ext(u)}>{esc(t)}</a></li>' for t, u in g['sources']) + '</ul></section>')
    same = [x for x in guides if x is not g and x['group'] == g['group']]
    more = (same + [x for x in guides if x is not g and x not in same])[:3]
    mins = max(1, round(g['words'] / 220))
    return f'''{head(g["seo"] + " · GeoHistory", g["desc"], file, image, ld)}
<body>
{header("guides", "../")}
<main class="wrap era guide">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="../">Map</a><span aria-hidden="true">/</span><a href="index.html">Guides</a></nav>
  <h1>{esc(g["title"])}</h1>
  <p class="updated">{nice(g.get("updated", pub))} · about {mins} minutes to read</p>
  {chr(10).join("  " + x for x in b[:k]).strip()}
  {AD.format("top")}
  {chr(10).join("  " + x for x in b[k:]).strip()}
  {src}
  <p class="note">Written for GeoHistory with the help of an AI model, and checked against the sources above and the map's own data. If something is wrong, <a href="../contact.html">please tell us</a>. <a href="../about.html#how">How these pages are made</a>.</p>
  {AD.format("bottom")}
  <section class="more"><h2>More guides</h2><ul class="gcards">{"".join(card(x) for x in more)}</ul></section>
  {footer("../")}
</main>
</body>
</html>
'''


def index_html(guides):
    desc = 'Twelve guides to history on the map: the largest empires, the scramble for Africa, the four empires that fell after 1914, how old today\'s borders are, and how to read an old map.'
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Guides to history on the map', 'description': desc, 'url': f'{SITE_URL}guides/index.html',
          'isPartOf': {'@type': 'WebSite', '@id': f'{SITE_URL}#website', 'name': 'GeoHistory', 'url': SITE_URL}}
    secs = ''.join(f'<section><h2>{a}</h2><p>{b}</p><ul class="gcards">{"".join(card(g) for g in guides if g["group"] == a)}</ul></section>\n  ' for a, b in GROUPS)
    return f'''{head("History guides with maps: empires, wars and borders · GeoHistory", desc, "index.html", "assets/share.png", ld, "website")}
<body>
{header("guides", "../")}
<main class="wrap era">
  <h1>Guides</h1>
  <p class="sub">The map shows what changed. These guides are about why. Many of the figures in them were measured on our own maps, and each guide has links that open the map at the year it is talking about.</p>
  {secs}
  <p class="note">Looking for one year? The <a href="../pages/index.html">eras and regions</a> pages cover twenty famous years, six regions each.</p>
  {footer("../")}
</main>
</body>
</html>
'''


# ---- the plain pages: file, menu entry, its Spanish page
PLAIN = [('about.html', 'about', 'about.html'), ('contact.html', 'contact', 'contact.html'), ('privacy.html', '', 'privacy.html'),
         ('terms.html', '', 'terms.html'), ('sources.html', '', None)]


def plain(text, cur, es):
    text = re.sub(r'<header class="top">.*?</header>', lambda _m: header(cur, '', es), text, flags=re.S)
    return re.sub(r'<footer>.*?</footer>', lambda _m: footer(), text, flags=re.S)


def sitemap(guides):
    p = os.path.join(ROOT, 'sitemap.xml')
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'\n  <url><loc>[^<]*/(?:guides/[^<]*|sources\.html)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>', '', s)
    add = [f'  <url><loc>{SITE_URL}sources.html</loc></url>', f'  <url><loc>{SITE_URL}guides/index.html</loc></url>'] \
        + [f'  <url><loc>{SITE_URL}guides/{g["slug"]}.html</loc><lastmod>{g.get("updated", PUBLISHED)}</lastmod></url>' for g in guides]
    k = s.find(f'\n  <url><loc>{SITE_URL}pages/')
    k = s.index('</urlset>') - 1 if k < 0 else k
    return p, s[:k] + '\n' + '\n'.join(add) + s[k:]


def broken(pages):
    """Links and pictures inside the site that lead nowhere, in the pages given {rel: html}."""
    bad = []
    for rel, text in pages.items():
        for u in re.findall(r'(?:href|src)="([^"]+)"', text):
            if re.match(r'https?:|mailto:|#|data:', u):
                continue
            path = u.split('?')[0].split('#')[0]
            p = os.path.normpath(os.path.join(ROOT, os.path.dirname(rel), path or os.path.basename(rel)))
            if os.path.relpath(p, ROOT) in pages:
                continue
            if not os.path.exists(p):
                bad.append(f'{rel}: {u}')
    return bad


def main(check=False):
    guides = load()
    pages = {f'guides/{g["slug"]}.html': guide_html(g, guides, PUBLISHED) for g in guides}
    pages['guides/index.html'] = index_html(guides)
    for f, cur, es in PLAIN:
        with open(os.path.join(ROOT, f), encoding='utf-8') as fh:
            pages[f] = plain(fh.read(), cur, es)
    bad = broken(pages)
    for b in bad:
        print('broken link', b)
    p, s = sitemap(guides)
    stale = []
    for path, text in [(os.path.join(ROOT, r), t) for r, t in pages.items()] + [(p, s)]:
        old = open(path, encoding='utf-8').read() if os.path.isfile(path) else None
        if old != text:
            stale.append(os.path.relpath(path, ROOT))
            if not check:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(text)
    print(('out of date: ' if check else 'written: ') + (', '.join(stale) or 'nothing'))
    return 1 if bad or (check and stale) else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
