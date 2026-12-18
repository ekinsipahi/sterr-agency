"""A personal WhatsApp message for every business in a lead list from uk_no_website_leads.py.

    .venv/bin/python tools/uk_outreach_messages.py leads/uk_no_website_2026-12-18.csv
    .venv/bin/python tools/uk_outreach_messages.py leads/... --again     # rebuild a list already sent

Everyone in a new list is written to leads/contacted.csv; later lists skip those phone numbers, so nobody
is messaged twice.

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
    return "your profile looks good."


def message(row, i):
    name = short_name(row["name"])
    one, word = TRADE.get(row["sector"], ("a tradesperson", "tradesperson"))
    reviews = int(row["reviews"] or 0)
    rating = row["rating"].rstrip("0").rstrip(".") if row["rating"] else ""
    opener = OPENERS[i % len(OPENERS)].format(name=name)
    return (
        f"{opener}: {proof(reviews, rating)}\n\n"
        f"But there's no website, so people in {row['city']} who find you can't see more, and more and more of them "
        f"now ask ChatGPT or Google's AI for \"a good {word} near me\". If you're not properly online, you're not the one it suggests.\n\n"
        "We're Sterr Agency. For £599 a month we build your website, run your marketing as your agency and run a "
        "customer acquisition programme. We'll make you stand out more on Google Maps and in AI answers like ChatGPT, "
        "and bring you more people. "
        "We bring you customers: if nobody calls in the first 90 days, you get your money back and keep the website as a gift.\n\n"
        "We're Sterr Technologies OÜ, a registered EU company (Estonia), and payments go through Stripe. "
        f"Shall we start together? {PAGE}\n\n"
        "(Not interested? Just reply \"no thanks\" and I won't message again.)"
    )


CONTACTED = pathlib.Path(__file__).resolve().parents[1] / "leads" / "contacted.csv"


def digits(phone):
    return "".join(c for c in phone if c.isdigit())[-10:]   # last 10 digits: same number with or without +44/0


def contacted():
    if not CONTACTED.exists():
        return set()
    return {row["phone_key"] for row in csv.DictReader(CONTACTED.open(encoding="utf-8"))}


def remember(rows, list_name):
    """Every business in a message list counts as contacted, so later lists skip it."""
    new = not CONTACTED.exists()
    with CONTACTED.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["phone_key", "name", "city", "list"])
        for row in rows:
            w.writerow([digits(row["phone"]), row["name"], row["city"], list_name])


def main(path, again=False):
    """again: rebuild a list that was already sent (keeps everyone, records no one twice)."""
    src = pathlib.Path(path)
    done = set() if again else contacted()
    rows = [r for r in csv.DictReader(src.open(encoding="utf-8")) if r["phone"] and digits(r["phone"]) not in done]
    out = src.with_name(src.stem + "_messages.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "city", "sector", "reviews", "rating", "phone", "whatsapp_with_message", "message"])
        for i, row in enumerate(rows):
            text = message(row, i)
            link = f"{row['whatsapp']}?text={urllib.parse.quote(text)}" if row["whatsapp"] else ""
            w.writerow([row["name"], row["city"], row["sector"], row["reviews"], row["rating"], row["phone"], link, text])
    write_html(src.with_name(src.stem + "_messages.html"), rows)
    if not again:
        remember(rows, src.name)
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
    main(sys.argv[1], again="--again" in sys.argv)
