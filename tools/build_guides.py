"""The guides (guides/<slug>.html and guides/index.html) from tools/curated/guides/*.md, their Spanish versions
(es/guides/, from tools/curated/guides_es/*.md: the same files, slugs and pictures), and the one menu and footer of
every plain page in both languages (about, contact, privacy, terms, sources; es/404.html has its own, by hand).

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
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from site_url import SITE_URL, ES_SITE_URL  # noqa: E402

PUBLISHED = '2026-12-30'   # the day the first guides were published
ES_PUBLISHED = '2026-12-31'
MONTHS = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre')


def nice_es(d):
    d = datetime.date.fromisoformat(d)
    return f'{d.day} de {MONTHS[d.month - 1]} de {d.year}'


# the two languages: where the sources and pages are, how far up the site's root is, and every phrase of the pages
EN = dict(
    code='en', src='tools/curated/guides', out='guides', url=SITE_URL, root='../', pub=PUBLISHED,
    nice=lambda d: datetime.date.fromisoformat(d).strftime('%-d %B %Y'),
    groups=[('Empires', 'How large they were, how they grew and how they ended.'),
            ('Turning points', 'Years after which the map looked different.'),
            ('How maps work', 'Reading old maps, and what ours gets wrong.')],
    site='Site', guides='Guides', eras='Eras and regions', about='About', contact='Contact', open='Open the map', map='The map',
    sources='Sources and credits', privacy='Privacy policy', terms='Terms of service', crumb='Breadcrumb', crumbmap='Map',
    srcs='Sources', more='More guides', mins='about {} minutes to read', mapcredit='Map: GeoHistory.',
    ne='Borders from Natural Earth and Cliopatria.', clio='Borders from Cliopatria (Seshat, CC BY 4.0), approximate.',
    note='Written for GeoHistory with the help of an AI model, and checked against the sources above and the map\'s own data. If something is wrong, <a href="../contact.html">please tell us</a>. <a href="../about.html#how">How these pages are made</a>.',
    ititle='History guides with maps: empires, wars and borders · GeoHistory', iname='Guides to history on the map',
    idesc='Twelve guides to history on the map: the largest empires, the scramble for Africa, the four empires that fell after 1914, how old today\'s borders are, and how to read an old map.',
    isub='The map shows what changed. These guides are about why. Many of the figures in them were measured on our own maps, and each guide has links that open the map at the year it is talking about.',
    inote='Looking for one year? The <a href="../pages/index.html">eras and regions</a> pages cover twenty famous years, six regions each.')
ES = dict(
    code='es', src='tools/curated/guides_es', out='es/guides', url=ES_SITE_URL, root='../../', pub=ES_PUBLISHED, nice=nice_es,
    groups=[('Imperios', 'Qué tamaño tuvieron, cómo crecieron y cómo terminaron.'),
            ('Puntos de inflexión', 'Años después de los cuales el mapa era otro.'),
            ('Cómo funcionan los mapas', 'Cómo leer mapas antiguos y en qué se equivoca el nuestro.')],
    site='Sitio', guides='Guías', eras='Épocas y regiones', about='Acerca de', contact='Contacto', open='Abrir el mapa', map='El mapa',
    sources='Fuentes y créditos', privacy='Política de privacidad', terms='Condiciones de uso', crumb='Ruta de navegación', crumbmap='Mapa',
    srcs='Fuentes', more='Más guías', mins='unos {} minutos de lectura', mapcredit='Mapa: GeoHistory.',
    ne='Fronteras de Natural Earth y Cliopatria.', clio='Fronteras de Cliopatria (Seshat, CC BY 4.0), aproximadas.',
    note='Texto escrito para GeoHistory con ayuda de un modelo de IA, contrastado con las fuentes de arriba y con los datos del propio mapa, y traducido del inglés también con IA. Si algo está mal, <a href="../contact.html">dínoslo, por favor</a>. <a href="../about.html#how">Cómo se hacen estas páginas</a>.',
    ititle='Guías de historia con mapas: imperios, guerras y fronteras · GeoHistory', iname='Guías de historia en el mapa',
    idesc='Doce guías de historia en el mapa: los mayores imperios, el reparto de África, los cuatro imperios que cayeron después de 1914, la edad de las fronteras de hoy y cómo leer un mapa antiguo.',
    isub='El mapa muestra qué cambió. Estas guías tratan del porqué. Muchas de sus cifras se midieron en nuestros propios mapas, y cada guía tiene enlaces que abren el mapa en el año del que habla.',
    inote='¿Buscas un año concreto? Las páginas de <a href="../pages/index.html">épocas y regiones</a> recorren veinte años famosos, con seis regiones cada uno.')
LANGS = (EN, ES)
ORDER = ['largest-empires', 'mongol-empire', 'scramble-for-africa', 'end-of-empires',
         'fall-of-constantinople', 'peace-of-westphalia', 'germany-and-italy', 'four-empires-that-vanished',
         'how-old-are-todays-borders', 'how-to-read-a-historical-map', 'where-this-map-is-wrong', 'history-map-in-the-classroom']
esc = lambda s: html.escape(s, quote=True)


# ---- the menu and the footer of every plain page (tools/build_pages.cjs has the same for the era pages)
def header(cur, L, up='', other=None):
    """`up`: from the page to the front page of its language; `other`: the same page's file on the other language's site."""
    root = up + ('../' if L is ES else '')
    link = lambda href, text, key: f'<a href="{up}{href}"{" aria-current=" + chr(34) + "page" + chr(34) if cur == key else ""}>{text}</a>'
    lang = '' if other is None else (f'<a class="lang" href="{ES_SITE_URL}{other}" hreflang="es" lang="es" title="Versión en español">ES</a>' if L is EN else
                                     f'<a class="lang" href="{SITE_URL}{other}" hreflang="en" lang="en" title="English version">EN</a>')
    return (f'<header class="top"><div class="in"><a class="logo" href="{up or "./"}"><img src="{root}assets/icon.svg" alt="" width="28" height="28">GeoHistory</a>'
            f'<nav aria-label="{L["site"]}">{link("guides/index.html", L["guides"], "guides")}{link("pages/index.html", L["eras"], "eras")}'
            f'{link("about.html", L["about"], "about")}{link("contact.html", L["contact"], "contact")}{lang}<a class="cta" href="{up or "./"}">{L["open"]}</a></nav></div></header>')


def footer(L, up=''):
    foot = [('', 'map'), ('guides/index.html', 'guides'), ('pages/index.html', 'eras'), ('sources.html', 'sources'),
            ('about.html', 'about'), ('contact.html', 'contact'), ('privacy.html', 'privacy'), ('terms.html', 'terms')]
    return '<footer>' + ''.join(f'<a href="{(up + h) or "./"}">{L[t]}</a>' for h, t in foot) + '</footer>'


# ---- the small Markdown
def inline(t):
    t = esc(t).replace('&#x27;', "'")
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{m[2]}"{ext(m[2])}>{m[1]}</a>', t)


def ext(url):
    return ' rel="noopener"' if url.startswith('http') else ''


def blocks(body, title, L):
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
            # (Spanish: the pictures are the English pages' own, one folder further up)
            src = m[2].replace('../', L['root']) if '/' in m[2] else ('' if L is EN else '../../guides/') + f'img/{m[2]}.webp'
            figs += 1
            load = '' if figs == 1 else ' loading="lazy" decoding="async"'
            out.append(f'<figure class="mapfig"><img src="{src}" width="1200" height="750" alt="{esc(m[1])}"{load}>'
                       f'<figcaption>{inline(m[3])} <span class="credit">{L["mapcredit"]} {credit(m[2], L)}</span></figcaption></figure>')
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


def credit(name, L):
    y = int(re.search(r'(\d+)(?:\.webp)?$', name)[1])
    return L['ne'] if y >= 1886 else L['clio']


def slugify(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def load(L):
    out, src = {}, os.path.join(ROOT, L['src'])
    for f in sorted(os.listdir(src)):
        if not f.endswith('.md'):
            continue
        with open(os.path.join(src, f), encoding='utf-8') as fh:
            text = fh.read()
        if L is ES:   # "91 %" and "44 a. C." stay on one line
            text = re.sub(r'(?<=\d) (?=%)|(?<=\d) (?=a\. C\.|d\. C\.)|(?<=\b[ad]\.) (?=C\.)', '\u00a0', text)
        head, body = text.split('\n\n', 1)
        g = dict(ln.split(': ', 1) for ln in head.split('\n'))
        g['slug'], g['body'] = f[:-3], body
        g['blocks'], g['sources'] = blocks(body, f, L)
        g['words'] = len(re.sub(r'<[^>]+>', ' ', ' '.join(g['blocks'])).split())
        m = re.search(r'!\[[^\]]*\]\(([^ |]+)', body)
        g['pic'] = None if not m else (m[1].replace('../', '') if '/' in m[1] else f'guides/img/{m[1]}.webp')
        out[g['slug']] = g
    if sorted(out) != sorted(ORDER):
        sys.exit(f'{src} and ORDER differ: {set(out) ^ set(ORDER)}')
    if any(g['group'] not in dict(L['groups']) for g in out.values()):
        sys.exit(f'{src}: a group that is not in groups')
    return [out[s] for s in ORDER]


def css():
    with open(os.path.join(ROOT, 'css', 'page.css'), 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def head(title, desc, file, image, ld, L, kind='article'):
    url, root = f'{L["url"]}guides/{file}', L['root']
    return f'''<!doctype html>
<html lang="{L["code"]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="object-src 'none'; base-uri 'self'; form-action 'self'">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="canonical" href="{url}">
  <link rel="alternate" hreflang="en" href="{SITE_URL}guides/{file}">
  <link rel="alternate" hreflang="es" href="{ES_SITE_URL}guides/{file}">
  <meta property="og:type" content="{kind}">
  <meta property="og:site_name" content="GeoHistory">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE_URL}{image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{SITE_URL}{image}">
  <link rel="icon" type="image/png" sizes="32x32" href="{root}assets/favicon-32.png">
  <link rel="icon" type="image/svg+xml" href="{root}assets/icon.svg">
  <link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="{root}css/page.css?v={css()}">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
  <script defer src="{root}analytics.js"></script>
</head>'''


ORG = {'@type': 'Organization', 'name': 'GeoHistory', 'url': SITE_URL}
AD = '<div class="ad-slot" data-slot="guide-{}" aria-hidden="true"></div>'   # hidden until ads are switched on (analytics.js)


def card(g, L, h='h3'):
    img = f'<img src="{L["root"]}{g["pic"]}" width="1200" height="750" alt="" loading="lazy" decoding="async">' if g['pic'] else ''
    return f'<li><a class="gcard" href="{g["slug"]}.html">{img}<{h}>{esc(g["title"])}</{h}><p>{esc(g["short"])}</p></a></li>'


def guide_html(g, guides, L):
    file, pub = g['slug'] + '.html', L['pub']
    url = f'{L["url"]}guides/{file}'
    image = g['pic'] or 'assets/share.png'
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': g['title'], 'description': g['desc'], 'image': [SITE_URL + image],
           'mainEntityOfPage': url, 'datePublished': pub, 'dateModified': g.get('updated', pub), 'inLanguage': L['code'], 'author': ORG, 'publisher': ORG},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': 'GeoHistory', 'item': L['url']},
              {'@type': 'ListItem', 'position': 2, 'name': L['guides'], 'item': f'{L["url"]}guides/index.html'},
              {'@type': 'ListItem', 'position': 3, 'name': g['title'], 'item': url}]}]
    b = g['blocks']
    k = next((n for n, x in enumerate(b) if x.startswith('<h2') and n), len(b))   # the text before the first heading
    src = '' if not g['sources'] else (f'<section class="srcs"><h2 id="sources">{L["srcs"]}</h2><ul>'
                                       + ''.join(f'<li><a href="{u}"{ext(u)}>{esc(t)}</a></li>' for t, u in g['sources']) + '</ul></section>')
    same = [x for x in guides if x is not g and x['group'] == g['group']]
    more = (same + [x for x in guides if x is not g and x not in same])[:3]
    mins = max(1, round(g['words'] / 220))
    return f'''{head(g["seo"] + " · GeoHistory", g["desc"], file, image, ld, L)}
<body>
{header("guides", L, "../", "guides/" + file)}
<main class="wrap era guide">
  <nav class="crumbs" aria-label="{L["crumb"]}"><a href="../">{L["crumbmap"]}</a><span aria-hidden="true">/</span><a href="index.html">{L["guides"]}</a></nav>
  <h1>{esc(g["title"])}</h1>
  <p class="updated">{L["nice"](g.get("updated", pub))} · {L["mins"].format(mins)}</p>
  {chr(10).join("  " + x for x in b[:k]).strip()}
  {AD.format("top")}
  {chr(10).join("  " + x for x in b[k:]).strip()}
  {src}
  <p class="note">{L["note"]}</p>
  {AD.format("bottom")}
  <section class="more"><h2>{L["more"]}</h2><ul class="gcards">{"".join(card(x, L) for x in more)}</ul></section>
  {footer(L, "../")}
</main>
</body>
</html>
'''


def index_html(guides, L):
    desc = L['idesc']
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': L['iname'], 'description': desc, 'url': f'{L["url"]}guides/index.html', 'inLanguage': L['code'],
          'isPartOf': {'@type': 'WebSite', '@id': f'{SITE_URL}#website', 'name': 'GeoHistory', 'url': SITE_URL}}
    secs = ''.join(f'<section><h2>{a}</h2><p>{b}</p><ul class="gcards">{"".join(card(g, L) for g in guides if g["group"] == a)}</ul></section>\n  ' for a, b in L['groups'])
    return f'''{head(L["ititle"], desc, "index.html", "assets/share.png", ld, L, "website")}
<body>
{header("guides", L, "../", "guides/index.html")}
<main class="wrap era">
  <h1>{L["guides"]}</h1>
  <p class="sub">{L["isub"]}</p>
  {secs}
  <p class="note">{L["inote"]}</p>
  {footer(L, "../")}
</main>
</body>
</html>
'''


# ---- the plain pages, the same files in both languages: file, menu entry
PLAIN = [('about.html', 'about'), ('contact.html', 'contact'), ('privacy.html', ''), ('terms.html', ''), ('sources.html', '')]


def plain(text, cur, file, L):
    text = re.sub(r'<header class="top">.*?</header>', lambda _m: header(cur, L, '', file), text, flags=re.S)
    return re.sub(r'<footer>.*?</footer>', lambda _m: footer(L), text, flags=re.S)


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
    pages, per = {}, {}
    for L in LANGS:
        guides = per[L['code']] = load(L)
        for g in guides:
            pages[f'{L["out"]}/{g["slug"]}.html'] = guide_html(g, guides, L)
        pages[f'{L["out"]}/index.html'] = index_html(guides, L)
        for f, cur in PLAIN:
            rel = f if L is EN else 'es/' + f
            with open(os.path.join(ROOT, rel), encoding='utf-8') as fh:
                pages[rel] = plain(fh.read(), cur, f, L)
    # a translation says the same: as many headings, tables, figures, lists and sources as the English
    for a, b in zip(per['en'], per['es']):
        kinds = [[re.match(r'<(\w+)', x)[1] for x in g['blocks']] + [u for _t, u in g['sources']] for g in (a, b)]
        if kinds[0] != kinds[1]:
            sys.exit(f'{a["slug"]}: the Spanish guide is not built like the English one')
    bad = broken(pages)
    for b in bad:
        print('broken link', b)
    p, s = sitemap(per['en'])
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
