"""A personal WhatsApp message for every business in a lead list from uk_no_website_leads.py.

    .venv/bin/python tools/uk_outreach_messages.py leads/uk_no_website_2026-12-18.csv

Writes <list>_messages.csv next to it: the message, and for mobiles a wa.me link that opens WhatsApp with
the message already typed. The offer: £599 a month for website + agency service + customer acquisition;
nobody calls in 90 days = money back and the website is theirs. The openers vary so the messages don't
all read the same.
"""
import csv
import pathlib
import sys
import urllib.parse

PAGE = "sterragency.com/en/websites-for-plumbers-and-electricians/"
TRADE = {"plumber": ("a plumber", "plumber"), "electrician": ("an electrician", "electrician")}
OPENERS = (
    "Hi, I came across {name} on Google",
    "Hi there, I found {name} on Google Maps",
    "Hello, I was looking at {name} on Google",
    "Hi, I spotted {name} on Google",
)


def short_name(name):
    """'Sanco Services Ltd (Plumbing, Drainage…)' -> 'Sanco Services Ltd'."""
    for sep in (" (", " - ", " | ", " – "):
        name = name.split(sep)[0]
    return name.strip()


def proof(reviews, rating):
    if reviews >= 10 and rating:
        shown = "a perfect 5.0 rating" if rating == "5" else f"a {rating} rating"
        return f"{reviews} reviews and {shown}, great work!"
    if reviews >= 10:
        return f"{reviews} reviews, great work!"
    return "your Google profile looks good."


def message(row, i):
    name = short_name(row["name"])
    one, word = TRADE.get(row["sector"], ("a tradesperson", "tradesperson"))
    reviews = int(row["reviews"] or 0)
    rating = row["rating"].rstrip("0").rstrip(".") if row["rating"] else ""
    opener = OPENERS[i % len(OPENERS)].format(name=name)
    return (
        f"{opener}: {proof(reviews, rating)} But there's no website, so people in {row['city']} who find you there "
        f"have nowhere to click, and some of them call the next {word}.\n\n"
        "We're Sterr Agency. For £599 a month you get more than a website: we build your site, run your marketing "
        "as your agency and run a customer acquisition programme that sends local jobs your way. We bring you "
        "customers. If nobody calls in the first 90 days, you get your money back and the website stays yours as a gift. "
        "It's that simple.\n\n"
        "Everything is above board: we're Sterr Technologies OÜ, registered in Estonia and run from inside the EU, "
        f"and payments go through Stripe.\n\nShall we get started together? Here's how it works: {PAGE}\n\n"
        "(If you're not interested, just reply \"no thanks\" and I won't message again.)"
    )


def main(path):
    src = pathlib.Path(path)
    rows = list(csv.DictReader(src.open(encoding="utf-8")))
    out = src.with_name(src.stem + "_messages.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "city", "sector", "reviews", "rating", "phone", "whatsapp_with_message", "message"])
        for i, row in enumerate(rows):
            text = message(row, i)
            link = f"{row['whatsapp']}?text={urllib.parse.quote(text)}" if row["whatsapp"] else ""
            w.writerow([row["name"], row["city"], row["sector"], row["reviews"], row["rating"], row["phone"], link, text])
    write_html(src.with_name(src.stem + "_messages.html"), rows)
    print(f"{len(rows)} messages ({sum(1 for r in rows if r['whatsapp'])} with a WhatsApp link) -> {out} and .html")


def write_html(path, rows):
    """One card per business, one under another: who, the message, and a button that opens WhatsApp with it typed."""
    import html
    cards = []
    for i, row in enumerate(rows):
        text = message(row, i)
        if row["whatsapp"]:
            action = f'<a class="wa" href="{html.escape(row["whatsapp"] + "?text=" + urllib.parse.quote(text))}" target="_blank" rel="noopener">WhatsApp\'ta aç</a>'
        else:
            action = f'<a class="call" href="tel:{html.escape(row["phone"].replace(" ", ""))}">Ara: {html.escape(row["phone"] or "numara yok")}</a>'
        cards.append(f'''<section class="card"><div class="head"><b>{i + 1}. {html.escape(short_name(row["name"]))}</b>
<span>{html.escape(row["city"])} · {html.escape(row["sector"])} · {html.escape(row["reviews"] or "0")} yorum · {html.escape(row["phone"])}</span></div>
<pre id="m{i}">{html.escape(text)}</pre><div class="actions">{action}<button onclick="navigator.clipboard.writeText(document.getElementById('m{i}').innerText);this.textContent='Kopyalandı'">Kopyala</button></div></section>''')
    path.write_text('''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UK mesaj listesi</title><style>
body{font-family:system-ui,sans-serif;background:#0f0f0f;color:#eee;margin:0;padding:16px}main{max-width:760px;margin:0 auto}
.card{background:#1a1a1a;border:1px solid #333;border-radius:12px;padding:16px;margin:0 0 14px}.head b{font-size:17px}
.head span{display:block;color:#aaa;font-size:13px;margin-top:4px}pre{white-space:pre-wrap;font:14px/1.5 system-ui,sans-serif;color:#ddd;margin:12px 0}
.actions{display:flex;gap:8px;flex-wrap:wrap}a,button{border:0;border-radius:999px;padding:10px 16px;font-weight:600;font-size:14px;cursor:pointer;text-decoration:none}
.wa{background:#25d366;color:#05210f}.call{background:#d9f99d;color:#1a2e05}button{background:#333;color:#eee}
</style></head><body><main><h1>UK: website yok, mesaj listesi</h1><p>Yukarıdan aşağı: önce WhatsApp'ı olanlar, en çok yorumu olan en üstte.</p>
''' + "\n".join(cards) + "</main></body></html>", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
