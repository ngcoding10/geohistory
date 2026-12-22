# Going live: GeoHistory on its own domain, with Google AdSense

The code is ready, but **read section 0 first**. Ads are off and nothing loads until a publisher ID is set. These are the steps that only
the owner can do (buying the domain, the Google account), each followed by the one command that finishes it.

## 0. Before you turn ads on: the 1886 to 2019 borders
**Do not switch ads on until this is settled.** The state borders from 1886 to 2019 come from CShapes 2.0, whose licence is
[CC BY-NC-SA 4.0](https://icr.ethz.ch/data/cshapes/): **non-commercial** use only (see `CREDITS.md`). A site run to earn
ad money is hard to call non-commercial. Ways forward:
- email the CShapes authors (address on the page above) and ask for permission to use it on a site with ads, or
- draw those years from Cliopatria instead (CC BY 4.0, allows commercial use; already used here up to 1885), or
- run GeoHistory without ads.

Also watch the size: GitHub Pages publishes at most 1 GB, and the published files were about 750 MB on 22 December 2026.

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
1. Sign up at <https://adsense.google.com> with your Google account (name, address, payment and tax details).
   Apply with the site's **own domain**. On `ngcoding10.github.io` every project shares one address, so AdSense would review
   them all as one site, and `ads.txt` and `robots.txt` are only read at the root of that address, not in this folder.
   The account holder must be 18 or older (otherwise a parent or guardian signs up).
2. Run `python3 tools/go_live.py --adsense ca-pub-XXXXXXXXXXXXXXXX` (the ID from AdSense → Account → Settings) and push.
   It writes `ads.txt`, puts the ID in the ads loader and adds the verification tag AdSense looks for on the home page.
3. In AdSense → Sites, add the domain and request review. Approval usually takes from a few days to a few weeks.
4. In AdSense → Privacy & messaging, create the **European regulations** consent message (Google's own, free). The
   privacy page already says one is shown to visitors from the EEA, the UK and Switzerland.
   Create the **US state regulations** message there too: it gives visitors the opt-out link those laws ask for.
5. After approval, either switch on **Auto ads** for the site (no more steps), or make Display ad units under
   Ads → By ad unit and put them in the ad spaces this site already has:
   `python3 tools/go_live.py --slot default=1234567890` (one unit for every space), or one per space by name: `--slot era-top=… --slot era-bottom=… --slot index-top=…` (on the era pages).
   A space with no unit stays hidden, so there are never empty boxes.
