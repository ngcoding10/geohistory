"""The site's public address, set in ONE place: SITE_URL below.

Canonical links, Open Graph/Twitter URLs, sitemap.xml and robots.txt all use it. Static pages cannot read a shared
constant at run time, so after changing SITE_URL (e.g. when the custom domain is chosen) run
    python3 tools/site_url.py
which finds the address currently in robots.txt and replaces it in every file below. `--check` only reports
whether the files match SITE_URL (exit 1 if not).
(The guides take the address when tools/build_guides.py makes them. 404.html works out its own base path at run time and needs no change. The era and region pages in pages/ take
the address from here when tools/build_pages.cjs makes them: run it again after a change.)
"""
import os
import re
import sys

SITE_URL = 'https://ngcoding10.github.io/geohistory/'   # must end with '/'
# the Spanish site, its own repository (ngcoding10/geohistory-es, written by tools/build_es_repo.py)
ES_SITE_URL = 'https://ngcoding10.github.io/geohistory-es/'

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ['index.html', 'about.html', 'contact.html', 'privacy.html', 'terms.html', 'sources.html', 'sitemap.xml', 'robots.txt']


def current():
    with open(os.path.join(ROOT, 'robots.txt'), encoding='utf-8') as f:
        m = re.search(r'^Sitemap:\s*(\S+?)sitemap\.xml\s*$', f.read(), re.M)
    if not m:
        sys.exit('robots.txt has no Sitemap line')
    return m.group(1)


def main(check=False):
    assert SITE_URL.endswith('/'), 'SITE_URL must end with /'
    old = current()
    if old == SITE_URL:
        print('site URL up to date:', SITE_URL)
        return 0
    if check:
        print(f'site URL is {old}, SITE_URL is {SITE_URL}: run tools/site_url.py')
        return 1
    for rel in FILES:
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            continue
        with open(p, encoding='utf-8') as f:
            text = f.read()
        if old in text:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text.replace(old, SITE_URL))
            print('updated', rel)
    if 'index.html' in FILES:   # index.html changed, so its build hash must be refreshed
        import build_assets
        build_assets.main()
    return 0


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main('--check' in sys.argv))
