# Promotion pages: keywords per language

The "advertise on Instagram / TikTok" pages (apps/growth/promo.py, copy in apps/growth/pages/promo/<code>.py).
They are organic pages and Google Ads landing pages at once, with the same packages and order form as the follower pages.

Source: Ubersuggest, 1 December 2026. Volume is monthly searches in the country named; CPC is in US dollars.

## Live (13 languages)

| Lang | Instagram page | TikTok page | Main search terms (volume, CPC) |
|---|---|---|---|
| tr | /instagram-reklam/ | /tiktok-reklam/ | instagram reklam vermek 6,600 ($0.64) · instagram reklam verme 5,400 ($2.11) · instagram reklam ücreti 1,000 · instagram reklam fiyatları 880 ($0.68) · instagram reklam ücretleri 880 · tiktok reklam 720 ($1.23) · tiktok reklam verme 590 ($2.30) · tiktok reklam maliyeti nedir 140 |
| de | /de/instagram-werbung/ | /de/tiktok-werbung/ | instagram werbung 1,900 ($4.47) · tiktok werbung 720 ($22.63) · instagram werbung schalten 590 ($11.07) · instagram werbung preis 480 · preise 390 · kosten 390 · tiktok werbung schalten 110 · was kostet instagram werbung 90 · lohnt sich instagram werbung 70 |
| nl | /nl/instagram-adverteren/ | /nl/tiktok-adverteren/ | instagram adverteren 720 ($5.66) · adverteren op instagram 720 ($4.31) · kosten adverteren op instagram 480 · tiktok adverteren 320 ($18.29) · instagram adverteren kosten 210 · instagram adverteren uitbesteden 90 · wat kost adverteren op instagram 70 |
| pl | /pl/reklama-na-instagramie/ | /pl/reklama-na-tiktoku/ | reklama na instagramie 720 ($3.71) · reklama na tiktoku 390 ($5.16) · ile kosztuje reklama na instagramie 320 · reklama na instagramie cena 140 |
| it | /it/sponsorizzare-instagram/ | /it/pubblicita-tiktok/ | sponsorizzare instagram 720 ($6.32, difficulty 10) · pubblicità instagram 480 ($5.80) · costi pubblicità instagram 110 ($9.75) · pubblicità tiktok 70 |
| fr | /fr/publicite-instagram/ | /fr/publicite-tiktok/ | publicité instagram 590 ($5.57) · publicité tiktok 170 ($16.59) · publicité instagram prix 140 · publicité tiktok prix 110 · prix publicité tiktok 90 · tarif publicité instagram 70 |
| es | /es/publicidad-instagram/ | /es/publicidad-tiktok/ | Spain: publicidad instagram 210 ($3.91) · precios publicidad instagram 170 · precio publicidad instagram 140 · pagar publicidad instagram 110 · promocionar instagram 90 · publicidad tiktok 70 ($38.85) · Mexico: publicidad instagram 170 |
| en | /en/instagram-promotion/ | /en/tiktok-promotion/ | US: tiktok promotion 8,100 ($10.17) · is tiktok promotion worth it 880 · instagram promotion 480 ($12.85) · instagram promotion services 320 · tiktok promotion pack 210 ($17.95) · instagram promotion service 170 ($17.05) · tiktok promotion cost 110 |
| ru | /ru/reklama-v-instagram/ | /ru/reklama-v-tiktok/ | Kazakhstan (Russian): реклама в инстаграм 260 ($2.45). Ubersuggest has no Russia location, and Google Ads doesn't serve ads in Russia. |
| uk | /uk/reklama-v-instagram/ | /uk/reklama-v-tiktok/ | реклама в інстаграм 320 ($2.45) · скільки коштує реклама в інстаграм 50 ($0.89) · реклама в інстаграм ціна 30 |
| ro | /ro/promovare-instagram/ | /ro/promovare-tiktok/ | promovare tiktok 170 ($5.03) · promovare instagram 110 ($1.24) · promovare tiktok pret 90 ($2.49) |
| ar | /ar/iilanat-instagram/ | /ar/iilanat-tiktok/ | Saudi Arabia: اعلان تيك توك 390 ($2.41) · اعلانات انستقرام 140 ($10.09) · اعلان انستقرام 90 ($10.38). Many of these searches look for the ads manager itself. |
| sv | /sv/annonsera-pa-instagram/ | /sv/annonsera-pa-tiktok/ | annonsera på instagram 170 ($7.54) · instagram annonsering 170 ($6.97) |

## Not live yet (small demand)

| Lang | Terms (volume, CPC) | Note |
|---|---|---|
| da | annoncering på instagram 50 ($3.16) | Could be an ad-only page (`"index": False`) |
| no | annonsering på instagram 50 ($3.96) | Same |
| az | instagram reklam 50 ($3.58) | Same |

## Things to know when writing or running ads

- Most of these searches come from people who want to run the platform's own ads (Ads Manager, the boost/Promote button).
  Every page says plainly that this is something else: a fixed monthly package that shows the profile to the visitors of our own network.
- Searches with a price word (kosten, prix, precio, fiyatları, cena, costi) fit best: the pages compare auction pricing with the fixed package price.
- Avoid "free" searches (kostenlos, gratis, ücretsiz, darmowa). The site never uses these words, and the copy check rejects them.
- The network figure lives in `promo.NETWORK`: more than 15,000 visitors a month from 180+ countries, measured in Linksterr's GA4 for November 2026 (15,579 visitors, 181 countries).
  Update it there when it changes; never name the network's site on these pages.
- A new language goes live by adding `apps/growth/pages/promo/<code>.py`. Set `"index": False` for an ad-only page: it gets noindex and stays out of the sitemap and hreflang.
- Check the copy with `validate.check_promo(code)`, which `PromoTests` runs for every language.
