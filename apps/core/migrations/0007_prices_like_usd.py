"""Turkish packages follow the new USD plans (user decision, 2026-12-17): $749 / $1,499 / $2,499 at
1 USD = 51.31 TL, rounded with the 9 rule: Kıvılcım 38.499 ₺, İvme 76.999 ₺, Hakimiyet 127.999 ₺."""
from django.db import migrations

NEW = {"kivilcim": 38499, "ivme": 76999, "hakimiyet": 127999}
OLD = {"kivilcim": 50000, "ivme": 90000, "hakimiyet": 150000}


def apply(prices):
    def run(apps, schema_editor):
        Package = apps.get_model("core", "Package")
        for slug, price in prices.items():
            Package.objects.filter(slug=slug).update(price=price)
    return run


class Migration(migrations.Migration):
    dependencies = [("core", "0006_package_features_no_seo")]
    operations = [migrations.RunPython(apply(NEW), apply(OLD))]
