# Going live: GeoHistory on its own domain, with Google AdSense

The code is ready. Ads are off and nothing loads until a publisher ID is set. These are the steps that only
the owner can do (buying the domain, the Google account), each followed by the one command that finishes it.

## 0. Before you turn ads on: licences
The borders of 1886 to 2019 used to come from a dataset for **non-commercial** use only. Since 22 December 2026 they are drawn for
GeoHistory from Natural Earth (public domain) and Cliopatria (CC BY 4.0), which both allow a site with ads. Two rules stay:
- keep the credits in the map's "Sources" window and in `CREDITS.md`: Cliopatria's licence and Wikipedia's require them;
- before you add a new map or dataset, check its licence: "NC" or "non-commercial" means it cannot be on a site with ads.

Also watch the size: GitHub Pages publishes at most 1 GB, and the published files were about 855 MB on 30 December 2026
(750 MB on 22 December; the data rebuild of 25 December added most of the rest). The next large data build could pass the limit. To measure it:
`git ls-files -z | grep -zvE '^(tools|es|data/timelines)/|^\.' | xargs -0 du -cb | grep total`.

## Google Search Console
The site can be listed by Google as it is: every page is in the sitemap, has its own address, title and description, and none is
blocked. Search Console makes that faster and shows which searches bring people. Only you can do this part, with your Google account:
1. Open <https://search.google.com/search-console>, choose **URL prefix** and enter `https://ngcoding10.github.io/geohistory/` (with the `/` at the end), or the new
   domain once you have one.
2. Under **HTML tag**, copy the code and run `python3 tools/go_live.py --google-verify '<the tag>'`, push, wait a minute for the page to be published, and press **Verify**.
3. Under **Sitemaps**, add `sitemap.xml`.
4. Under **URL inspection**, paste the home page and press **Request indexing**. Listing takes from a few days to a few weeks, and
   nobody can promise a position.
What Google lists: the home page and the text pages (guides, eras and regions, about, sources). Single years and states inside the map are not pages of
their own.

## 1. Domain (planned name: `atlasrewind`)
1. Buy the domain from any registrar (e.g. Cloudflare, Porkbun, Namecheap).
2. Add these DNS records at the registrar:
   - four `A` records for `@`: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - four `AAAA` records for `@`: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
   - one `CNAME` record for `www` pointing to `ngcoding10.github.io`
3. Run `python3 tools/go_live.py --domain <your-domain>` and push to the branch GitHub Pages publishes.
   It writes `CNAME` and moves every canonical link, share tag, sitemap and robots.txt to the new address.
4. GitHub: repo Settings → Pages → Custom domain shows the domain; tick **Enforce HTTPS** once the certificate is ready.
   Also verify the domain under your account Settings → Pages, so no one else can claim it.
   The old `ngcoding10.github.io` address then redirects to the new one by itself.
5. The suggestion form and admin page use the shared Firebase project `combination-23e84`. Add the new domain (and `www.` with it) in:
   - Firebase console → Authentication → Settings → **Authorized domains**
   - Google Cloud console → Security → reCAPTCHA → the App Check key → **Domains**
   - the shared backend, [backend-combination](https://github.com/ngcoding10/backend-combination): add the new address to the
     `CORS` list in `functions/index.js` and deploy the functions. **Easy to miss:** the list only allows the github.io
     addresses, so without this every server feature (the suggestion form and its admin page) fails on the new domain.
   Without these, sign-in and saving to the cloud stop working on the new address.
6. Map preferences saved in the browser start fresh on the new address (nothing important is lost).

## 2. AdSense
Before you apply, read the twelve guides and the comments on the era pages yourself. They were drafted with an AI model and checked by one,
and no person has checked them. Correct what you would not sign: the texts are in `tools/curated/guides/` and `tools/curated/era_notes/`
(then run `python3 tools/build_guides.py` and `node tools/build_pages.cjs`). It also helps to wait until Google has listed the new pages.

1. Sign up at <https://adsense.google.com> with your Google account (name, address, payment and tax details).
   Apply with the site's **own domain**. On `ngcoding10.github.io` every project shares one address, so AdSense would review
   them all as one site, and `ads.txt` and `robots.txt` are only read at the root of that address, not in this folder.
   The account holder must be 18 or older (otherwise a parent or guardian signs up).
2. Run `python3 tools/go_live.py --adsense ca-pub-XXXXXXXXXXXXXXXX` (the ID from AdSense → Account → Settings) and push.
   It writes `ads.txt`, puts the ID in the ads loader and adds the verification tag AdSense looks for on the home page. It also changes the
   about, privacy and terms pages from "no ads today" to the wording for a site with ads (cookies, consent, how to opt out). Read them once before you push.
3. In AdSense → Sites, add the domain and request review. Approval usually takes from a few days to a few weeks.
4. In AdSense → Privacy & messaging, create the **European regulations** consent message (Google's own, free). Do this
   before any ad is shown: from step 2 on, the privacy page says that visitors from the EEA, the UK and Switzerland see one.
   Create the **US state regulations** message there too: it gives visitors the opt-out link those laws ask for.
5. After approval, either switch on **Auto ads** for the site (no more steps), or make Display ad units under
   Ads → By ad unit and put them in the ad spaces this site already has:
   `python3 tools/go_live.py --slot default=1234567890` (one unit for every space), or one per space by name: `--slot era-top=… --slot era-bottom=… --slot index-top=…` (on the era pages) and `--slot guide-top=… --slot guide-bottom=…` (on the guides).
   A space with no unit stays hidden, so there are never empty boxes.

## 3. The Spanish site
It is its own repository, written from this one: a change to a page in `es/` shows there only after
`python3 -s tools/build_es_repo.py <clone of geohistory-es> --keep` (README, "Spanish") and a push of that clone. This was last done on
30 December 2026, with the corrected about, privacy and terms pages. Do it again after step 2.
