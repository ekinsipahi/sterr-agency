"""UK local businesses without a website, from the Google Places API (New): the legitimate way to read
Google Business Profiles (no scraping of Maps pages).

    GOOGLE_PLACES_API_KEY=... in .env (Google Cloud: enable "Places API (New)", billing on)
    .venv/bin/python tools/uk_no_website_leads.py                     # default cities x sectors
    .venv/bin/python tools/uk_no_website_leads.py --cities Leeds --sectors plumber,barber

Writes leads/uk_no_website_<date>.csv: name, sector, city, phone, a wa.me link for mobiles, address, rating, reviews, maps link and
a note when the "website" is only a Facebook or Instagram page (also a prospect). The API returns no email
addresses: Google Business Profiles don't publish one.
"""
import argparse
import csv
import datetime
import json
import pathlib
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CITIES = ["London", "Manchester", "Birmingham", "Leeds", "Glasgow"]
SECTORS = ["plumber", "electrician", "builder", "cleaning service", "barber", "beauty salon", "cafe", "car repair"]
FIELDS = ",".join(["places.id", "places.displayName", "places.formattedAddress", "places.nationalPhoneNumber", "places.internationalPhoneNumber", "places.websiteUri",
                   "places.rating", "places.userRatingCount", "places.googleMapsUri", "places.businessStatus",
                   "places.primaryTypeDisplayName", "nextPageToken"])
SOCIAL = ("facebook.com", "instagram.com", "tiktok.com", "linktr.ee", "wa.me")


def whatsapp(place):
    """wa.me link for a UK mobile (07…, +44 7…): in practice only mobiles have WhatsApp."""
    digits = "".join(c for c in place.get("internationalPhoneNumber", "") if c.isdigit())
    return f"https://wa.me/{digits}" if digits.startswith("447") else ""


def api_key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("GOOGLE_PLACES_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GOOGLE_PLACES_API_KEY is missing in .env")


def search(key, query, page_token=None):
    body = {"textQuery": query, "regionCode": "GB", "pageSize": 20}
    if page_token:
        body["pageToken"] = page_token
    req = urllib.request.Request("https://places.googleapis.com/v1/places:searchText", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELDS})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Places API error {e.code}: {e.read().decode()[:300]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities", default=",".join(CITIES))
    ap.add_argument("--sectors", default=",".join(SECTORS))
    ap.add_argument("--pages", type=int, default=3, help="pages of 20 results per search (max 3)")
    ap.add_argument("--name", default="uk_no_website", help="file name prefix in leads/")
    args = ap.parse_args()
    key = api_key()
    seen, rows = set(), []
    for city in [c.strip() for c in args.cities.split(",") if c.strip()]:
        for sector in [s.strip() for s in args.sectors.split(",") if s.strip()]:
            token = None
            for _ in range(min(args.pages, 3)):
                data = search(key, f"{sector} in {city}", token)
                for p in data.get("places", []):
                    if p["id"] in seen or p.get("businessStatus") not in (None, "OPERATIONAL"):
                        continue
                    seen.add(p["id"])
                    site = p.get("websiteUri", "")
                    social = any(s in site for s in SOCIAL)
                    if site and not social:
                        continue   # has a real website
                    rows.append({"name": p.get("displayName", {}).get("text", ""), "sector": sector, "city": city,
                                 "phone": p.get("nationalPhoneNumber", ""), "whatsapp": whatsapp(p), "address": p.get("formattedAddress", ""),
                                 "rating": p.get("rating", ""), "reviews": p.get("userRatingCount", 0),
                                 "maps": p.get("googleMapsUri", ""), "note": f"only a social page: {site}" if social else "no website"})
                token = data.get("nextPageToken")
                if not token:
                    break
                time.sleep(2)   # the next page token needs a moment
    # Mobiles (WhatsApp) first, then most-reviewed: active businesses, easier to convince.
    rows.sort(key=lambda r: (not r["whatsapp"], -(r["reviews"] or 0)))
    out = ROOT / "leads" / f"{args.name}_{datetime.date.today()}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name", "sector", "city", "phone", "whatsapp", "address", "rating", "reviews", "maps", "note"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} businesses without a website, {sum(1 for r in rows if r['whatsapp'])} with a mobile (WhatsApp) -> {out}")


if __name__ == "__main__":
    main()
